"""단어 임베딩 기반 뉴스 분석과 엔비디아 주가 예측 알고리즘

뉴스 기사로 엔비디아(NVDA)의 다음 거래일 주가 상승·하락을 예측하는
규칙 기반 알고리즘 두 가지(자카드, 가중합)를 구현하고 비교한다.

실행 방법:  .venv/bin/python aimath.py

구성: [1] 설정  [2] 데이터 불러오기  [3] 전처리  [4] 단어 임베딩
      [5] 특징 만들기  [6] 예측 알고리즘  [7] 평가  [8] 시각화
      [9] 해석용 예시와 보고서  [10] 전체 실행
"""

import hashlib
import json
import math
import re
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # 화면 없이 파일로만 그림을 저장한다.
import matplotlib.pyplot as plt
import nltk
import numpy as np
import pandas as pd
import requests
import yfinance as yf
from gensim.models import Word2Vec
from matplotlib import font_manager
from matplotlib.colors import LinearSegmentedColormap
from sklearn.decomposition import PCA

# ============================================================
# [1] 설정 (config)
# ============================================================
SEED = 42
BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
RAW_DIR = DATA_DIR / "news_raw"
CACHE_DIR = DATA_DIR / "cache"
NLTK_DIR = DATA_DIR / "nltk_data"
RESULT_DIR = BASE_DIR / "results"
FIGURE_DIR = BASE_DIR / "figures"

TARGET = "NVDA"
TICKERS = ["AAPL", "AMZN", "BABA", "GOOG", "META", "MSFT", "NVDA", "TSLA"]
NEWS_URL = ("https://huggingface.co/datasets/David-Chew-HL/Tech-Stocks-News/"
            "resolve/main/{}_Alpaca_NLP.csv")

# 기간 설정: 비교 대상이 되는 '기준'과 예측할 '평가'를 시간순으로 나눈다.
NEWS_START = "2015-01-01"
PRICE_END = "2024-02-06"  # yfinance는 끝 날짜를 포함하지 않으므로 2월 5일까지 받는다.
PERIODS = {
    "검증": {"base": ("2015-01-01", "2019-12-31"), "test": ("2020-01-01", "2021-12-31")},
    "최종": {"base": ("2015-01-01", "2021-12-31"), "test": ("2022-01-01", "2024-01-30")},
}

MIN_DF = 5            # 기준 기간에 5일 미만 등장한 단어는 제거
COUNT_WINDOW = 20     # 평소 기사 수를 계산할 거래일 수
W2V_PARAMS = dict(sg=1, vector_size=100, window=5, min_count=5, epochs=10)
N_LIST = [5, 10, 20]
K_LIST = [1, 3, 5, 10, 20]
CHECK_WORDS = ["surge", "fall", "earnings", "chip", "export"]


# ============================================================
# [2] 데이터 불러오기 (data_loader)
# ============================================================
def load_news(ticker):
    """한 종목의 뉴스를 읽고 중복을 없앤다. 파일이 없으면 허깅페이스에서 받는다.

    'headline' 컬럼의 실제 내용은 기사 본문이므로 이름을 text로 바꾼다.
    """
    path = RAW_DIR / f"{ticker}.csv"
    if not path.exists():
        print(f"  {ticker} 뉴스 내려받는 중...")
        RAW_DIR.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".tmp")
        with requests.get(NEWS_URL.format(ticker), stream=True, timeout=60) as res:
            res.raise_for_status()
            with open(tmp, "wb") as f:
                for block in res.iter_content(1 << 20):
                    f.write(block)
        tmp.replace(path)
    news = pd.read_csv(path, dtype=str, keep_default_na=False)
    news = news.rename(columns={"headline": "text"})
    news["date"] = pd.to_datetime(news["date"], format="%Y-%m-%d")
    raw_count = len(news)
    news = news[news["date"] >= NEWS_START]
    # 같은 날짜에 같은 글이 여러 번 들어 있어 단어 수와 기사 수가 부풀려지므로 하나만 남긴다.
    news = news.drop_duplicates(["date", "text"]).reset_index(drop=True)
    return news, raw_count


def load_price():
    """NVDA 수정 종가를 받고, 다음 거래일 수익률과 정답 라벨을 만든다."""
    path = CACHE_DIR / "price.parquet"
    if path.exists():
        close = pd.read_parquet(path)["close"]
    else:
        data = yf.download(TARGET, start=NEWS_START, end=PRICE_END,
                           auto_adjust=True, progress=False)
        close = data["Close"].squeeze().rename("close")
        if close.empty:
            raise RuntimeError("주가를 받지 못했습니다. 인터넷 연결을 확인해 주세요.")
        close.index = pd.DatetimeIndex(close.index).tz_localize(None).normalize()
        close.to_frame().to_parquet(path)
    price = close.to_frame()
    price["next_return"] = price["close"].shift(-1) / price["close"] - 1
    # 정답: t+1 종가 > t 종가이면 1(상승), 아니면 0(하락)
    price["label"] = (price["close"].shift(-1) > price["close"]).astype(int)
    # 전날 등락 방향 베이스라인: t 종가 > t-1 종가이면 상승으로 예측
    price["prev_up"] = (price["close"] > price["close"].shift(1)).astype(int)
    return price


# ============================================================
# [3] 전처리 (preprocess)
# ============================================================
class Tokenizer:
    """본문을 소문자 단어로 나누고 불용어를 뺀 뒤 기본형으로 바꾼다."""

    def __init__(self):
        for name in ("stopwords", "wordnet", "omw-1.4"):
            if not any((NLTK_DIR / "corpora").glob(f"{name}*")):
                nltk.download(name, download_dir=str(NLTK_DIR), quiet=True)
        nltk.data.path.insert(0, str(NLTK_DIR))
        from nltk.corpus import stopwords
        from nltk.stem import WordNetLemmatizer
        self.stop = set(stopwords.words("english"))
        self.lemmatizer = WordNetLemmatizer()
        self.memo = {}  # 같은 단어를 다시 계산하지 않기 위한 저장소

    def base_form(self, word):
        """명사, 동사 순서로 기본형을 구한다. (예: chips→chip, surged→surge)"""
        if word not in self.memo:
            noun = self.lemmatizer.lemmatize(word, "n")
            self.memo[word] = self.lemmatizer.lemmatize(noun, "v")
        return self.memo[word]

    def __call__(self, text):
        # 알파벳만 남기면 문장부호와 숫자가 함께 제거된다.
        # don't 같은 불용어를 알아보도록 작은따옴표는 불용어 확인 뒤에 떼어낸다.
        words = re.findall(r"[a-z]+(?:'[a-z]+)?", text.lower().replace("’", "'"))
        words = [w.removesuffix("'s").replace("'", "") for w in words if w not in self.stop]
        # 'has'처럼 기본형으로 바꾼 뒤 불용어가 되는 경우도 있어 한 번 더 확인한다.
        return [b for w in words if w not in self.stop
                for b in [self.base_form(w)] if b not in self.stop]


def map_to_trading_day(dates, trading_days):
    """뉴스 날짜를 '그다음 거래일'로 옮긴다.

    데이터에 시각이 없어 장 마감 뒤 기사인지 알 수 없다. 당일 뉴스로 쓰면
    미래 정보가 섞일 수 있으므로 모든 뉴스를 다음 거래일의 뉴스로 처리한다.
    """
    pos = trading_days.searchsorted(dates.to_numpy(), side="right")
    padded = trading_days.append(pd.DatetimeIndex([pd.NaT]))  # 범위를 넘으면 빈 값
    return padded[pos]


def prepare_articles(trading_days):
    """8개 종목 뉴스를 토큰화하고 거래일을 붙인다. 오래 걸리므로 결과를 저장한다."""
    path, stat_path = CACHE_DIR / "articles.parquet", CACHE_DIR / "news_stats.json"
    if path.exists() and stat_path.exists():
        return pd.read_parquet(path), json.loads(stat_path.read_text())
    tokenizer, parts, stats = Tokenizer(), [], {"원본 행 수": {}, "중복 제거 후": {}}
    for ticker in TICKERS:
        news, raw_count = load_news(ticker)
        stats["원본 행 수"][ticker], stats["중복 제거 후"][ticker] = raw_count, len(news)
        tokens = [" ".join(tokenizer(t)) for t in news["text"]]
        ids = [hashlib.md5(t.encode()).hexdigest() for t in news["text"]]
        parts.append(pd.DataFrame({"ticker": ticker, "date": news["date"],
                                   "text_id": ids, "tokens": tokens}))
        print(f"  {ticker}: {raw_count:,}행 → 중복 제거 후 {len(news):,}행")
    articles = pd.concat(parts, ignore_index=True)
    articles["day"] = map_to_trading_day(articles["date"], trading_days)
    articles = articles.dropna(subset=["day"])
    articles.to_parquet(path)
    stat_path.write_text(json.dumps(stats, ensure_ascii=False))
    return articles, stats


# ============================================================
# [4] 단어 임베딩 (embedding)
# ============================================================
def train_embedding(base_end):
    """8개 종목의 기준 기간 기사로 skip-gram을 학습한다.

    평가 기간의 정보가 새지 않도록 base_end까지의 뉴스만 쓴다.
    workers=1이어야 같은 시드에서 항상 같은 결과가 나온다.
    """
    path = CACHE_DIR / f"word2vec_{base_end}.model"
    if path.exists():
        return Word2Vec.load(str(path)).wv
    articles = pd.read_parquet(CACHE_DIR / "articles.parquet")
    # 같은 기사가 여러 종목 파일에 들어 있으므로 학습에는 한 번만 쓴다.
    corpus = articles[articles["day"] <= base_end].drop_duplicates(["date", "text_id"])
    sentences = []
    for text in corpus["tokens"]:
        words = text.split()
        # gensim은 한 문장에서 10,000단어까지만 읽으므로 긴 글은 나누어 넣는다.
        sentences += [words[i:i + 10000] for i in range(0, len(words), 10000)]
    model = Word2Vec(sentences, seed=SEED, workers=1, **W2V_PARAMS)
    model.save(str(path))
    return model.wv


def check_embedding(wv):
    """주요 단어와 가장 비슷한 단어를 출력해 임베딩이 의미를 담는지 확인한다."""
    print(f"어휘 수: {len(wv):,}")
    lines = [f"어휘 수: {len(wv):,}"]
    for word in CHECK_WORDS:
        similar = (", ".join(f"{w}({s:.2f})" for w, s in wv.most_similar(word, topn=10))
                   if word in wv else "어휘에 없음")
        print(f"  {word}: {similar}")
        lines.append(f"{word}: {similar}")
    (RESULT_DIR / "embedding_check.txt").write_text("\n".join(lines), encoding="utf-8")


# ============================================================
# [5] 특징 만들기 (features)
# ============================================================
def compute_count_ratio(counts):
    """그날 기사 수 ÷ 직전 20거래일 평균 기사 수를 구한다.

    기사가 없는 날은 0개로 평균에 넣고, 초반에는 있는 날들로만 평균한다.
    직전 평균이 0이거나 없으면 나눌 수 없으므로 비율을 1로 둔다.
    """
    past_mean = counts.shift(1).rolling(COUNT_WINDOW, min_periods=1).mean()
    return (counts / past_mean.where(past_mean > 0)).fillna(1.0)


def compute_idf(doc_counters, base_days):
    """기준 기간만으로 DF와 IDF를 계산하고 DF가 5일 미만인 단어를 뺀다.

    전체 날 수는 '하루 문서'가 있는 날, 즉 뉴스가 있는 거래일의 수이다.
    """
    df = Counter()
    for day in base_days:
        df.update(doc_counters[day].keys())
    df = {w: c for w, c in df.items() if c >= MIN_DF}
    idf = {w: math.log(len(base_days) / c) for w, c in df.items()}
    return df, idf


def compute_tfidf(counter, idf):
    """하루 문서의 TF-IDF = (그날 등장 횟수) × IDF"""
    return {w: tf * idf[w] for w, tf in counter.items() if w in idf}


def top_words(tfidf, n):
    """TF-IDF 상위 n개 단어. 값이 같으면 알파벳순으로 정해 결과를 고정한다."""
    return [w for w, _ in sorted(tfidf.items(), key=lambda x: (-x[1], x[0]))[:n]]


def weighted_mean_vector(tfidf, wv):
    """TF-IDF 가중 평균 벡터 = Σ(TF-IDF × 단어 벡터) / Σ TF-IDF"""
    words = [w for w in tfidf if w in wv]
    weights = np.array([tfidf[w] for w in words])
    if len(words) == 0 or weights.sum() <= 0:
        return None
    return weights @ np.stack([wv[w] for w in words]).astype(float) / weights.sum()


def build_stage(name, articles, price, wv):
    """한 설정(검증 또는 최종)에 필요한 특징을 모두 계산해 묶는다."""
    (b0, b1), (t0, t1) = PERIODS[name]["base"], PERIODS[name]["test"]
    nvda = articles[articles["ticker"] == TARGET]
    counts = nvda.groupby("day").size().reindex(price.index, fill_value=0)
    ratio = compute_count_ratio(counts)
    # 거래일마다 그날 기사의 단어를 모두 모아 '하루 문서'를 만든다.
    docs = {day: Counter(" ".join(g).split()) for day, g in nvda.groupby("day")["tokens"]}
    trading = price.index
    base_all = trading[(trading >= b0) & (trading <= b1)]
    test_all = trading[(trading >= t0) & (trading <= t1)]
    base_docs = [d for d in base_all if docs.get(d)]
    df, idf = compute_idf(docs, base_docs)
    tfidf, mean_vec = {}, {}
    for day in [*base_docs, *(d for d in test_all if docs.get(d))]:
        scores = compute_tfidf(docs[day], idf)
        vec = weighted_mean_vector(scores, wv)
        if vec is not None:  # 쓸 수 있는 단어가 하나도 없는 날은 제외
            tfidf[day], mean_vec[day] = scores, vec
    base = pd.DatetimeIndex([d for d in base_all if d in tfidf])
    test = pd.DatetimeIndex([d for d in test_all if d in tfidf])
    sign = np.where(price["label"].reindex(base) == 1, 1, -1)
    return dict(name=name, base=base, test=test, base_total=len(base_all),
                test_total=len(test_all), test_all=test_all, df=df, idf=idf, tfidf=tfidf,
                mean_vec=mean_vec, counts=counts, ratio=ratio, sign=sign,
                label=price["label"].reindex(test).to_numpy())


# ============================================================
# [6] 예측 알고리즘 (algorithms)
# ============================================================
def jaccard_matrix(stage, n):
    """평가일(행)과 기준일(열)의 단어 집합 사이 자카드 유사도 |A∩B| / |A∪B|"""
    base = [set(top_words(stage["tfidf"][d], n)) for d in stage["base"]]
    test = [set(top_words(stage["tfidf"][d], n)) for d in stage["test"]]
    return np.array([[len(a & b) / len(a | b) for b in base] for a in test])


def day_vectors(stage, days, use_ratio=True):
    """하루 뉴스 벡터 = 가중 평균 벡터 × 기사 수 비율 (방향=내용, 크기=뉴스 양)"""
    return np.stack([stage["mean_vec"][d] * (stage["ratio"][d] if use_ratio else 1.0)
                     for d in days])


def distance_matrices(stage, use_ratio=True):
    """평가일과 기준일 벡터 사이의 유클리드 거리와 코사인 유사도를 구한다."""
    a = day_vectors(stage, stage["test"], use_ratio)
    b = day_vectors(stage, stage["base"], use_ratio)
    euclid = np.sqrt(((a[:, None, :] - b[None, :, :]) ** 2).sum(axis=2))
    norm = np.linalg.norm(a, axis=1)[:, None] * np.linalg.norm(b, axis=1)[None, :]
    return euclid, np.clip(a @ b.T / norm, -1, 1)


def nearest(similarity, k):
    """유사도가 가장 큰 k일의 위치. 값이 같으면 더 최근 날을 먼저 고른다."""
    newest_first = similarity[:, ::-1]
    order = np.argsort(-newest_first, axis=1, kind="stable")[:, :k]
    return similarity.shape[1] - 1 - order


def vote(neighbors, weights, sign):
    """점수 = Σ 가중치 × (다음 날 상승 +1, 하락 −1). 점수가 0 이상이면 상승 예측."""
    chosen = np.take_along_axis(weights, neighbors, axis=1)
    score = (chosen * sign[neighbors]).sum(axis=1)
    score[np.abs(score) < 1e-12] = 0  # 소수 계산 오차로 생긴 아주 작은 값은 0으로 본다.
    return (score >= 0).astype(int), score


WEIGHTED = {  # 이름: (이웃을 고르는 기준, 기사 수 비율을 곱하는지)
    "가중합 (a) 유클리드": ("euclid", "euclid", True),
    "가중합 (b) 코사인": ("cosine", "cosine", True),
    "가중합 (c) 조합": ("euclid", "cosine", True),
    "가중합 (c) 비율 제외": ("euclid", "cosine", False),
}


def run_weighted(stage, method, k, cache):
    """알고리즘 2: 고르는 기준과 가중치 기준을 바꿔 가며 (a)(b)(c)를 계산한다."""
    select, weigh, use_ratio = WEIGHTED[method]
    if use_ratio not in cache:
        cache[use_ratio] = distance_matrices(stage, use_ratio)
    euclid, cosine = cache[use_ratio]
    neighbors = nearest(-euclid if select == "euclid" else cosine, k)
    weights = 1 / (1 + euclid) if weigh == "euclid" else (1 + cosine) / 2
    pred, score = vote(neighbors, weights, stage["sign"])
    return dict(pred=pred, score=score, neighbors=neighbors, weights=weights, cosine=cosine)


def run_jaccard(stage, n, k, cache):
    """알고리즘 1: 단어 집합이 가장 비슷한 k일의 다음 날 등락으로 예측한다."""
    if n not in cache:
        cache[n] = jaccard_matrix(stage, n)
    neighbors = nearest(cache[n], k)
    pred, score = vote(neighbors, cache[n], stage["sign"])
    return dict(pred=pred, score=score, neighbors=neighbors, weights=cache[n])


# ============================================================
# [7] 평가 (evaluate)
# ============================================================
def select_parameters(stage):
    """검증 기간 정확도가 가장 높은 N, k를 고른다. 같으면 작은 값을 고른다."""
    accuracy = lambda r: float((r["pred"] == stage["label"]).mean())
    jc, wc = {}, {}
    jac = pd.DataFrame([{"N": n, "k": k, "정확도": accuracy(run_jaccard(stage, n, k, jc))}
                        for n in N_LIST for k in K_LIST])
    wei = pd.DataFrame([{"방법": m, "k": k, "정확도": accuracy(run_weighted(stage, m, k, wc))}
                        for m in WEIGHTED for k in K_LIST])
    jac.to_csv(RESULT_DIR / "validation_jaccard.csv", index=False, encoding="utf-8-sig")
    wei.to_csv(RESULT_DIR / "validation_weighted.csv", index=False, encoding="utf-8-sig")
    best = jac.loc[jac["정확도"].idxmax()]
    params = {"자카드": {"N": int(best["N"]), "k": int(best["k"]), "검증": best["정확도"]}}
    for m, g in wei.groupby("방법", sort=False):
        row = g.loc[g["정확도"].idxmax()]
        params[m] = {"k": int(row["k"]), "검증": row["정확도"]}
    return params, jac, wei


def evaluate_final(stage, price, params):
    """고른 파라미터로 평가 기간을 예측한다. 베이스라인도 같은 날짜로 비교한다."""
    wc = {}
    runs = {"자카드": run_jaccard(stage, params["자카드"]["N"], params["자카드"]["k"], {})}
    for m in WEIGHTED:
        runs[m] = run_weighted(stage, m, params[m]["k"], wc)
    preds = pd.DataFrame({m: r["pred"] for m, r in runs.items()}, index=stage["test"])
    preds["항상 상승"] = 1
    preds["전날 방향"] = price["prev_up"].reindex(stage["test"])
    return runs, preds


def summarize(preds, label, params):
    """정확도, 연도별 정확도, 혼동행렬, 상승 예측의 정밀도·재현율을 표로 만든다."""
    y, rows = pd.Series(label, index=preds.index), []
    for m in preds:
        p = preds[m]
        tp, fp = int(((p == 1) & (y == 1)).sum()), int(((p == 1) & (y == 0)).sum())
        fn, tn = int(((p == 0) & (y == 1)).sum()), int(((p == 0) & (y == 0)).sum())
        hit = p == y
        row = {"방법": m, "N": params.get(m, {}).get("N"), "k": params.get(m, {}).get("k"),
               "검증 정확도": params.get(m, {}).get("검증"), "정확도": hit.mean()}
        row |= {f"{yr}년": v for yr, v in hit.groupby(hit.index.year).mean().items()}
        row |= {"상승→상승(TP)": tp, "하락→상승(FP)": fp, "상승→하락(FN)": fn, "하락→하락(TN)": tn,
                "상승 정밀도": tp / (tp + fp) if tp + fp else np.nan,
                "상승 재현율": tp / (tp + fn) if tp + fn else np.nan}
        rows.append(row)
    table = pd.DataFrame(rows).astype({"N": "Int64", "k": "Int64"})
    table.round(4).to_csv(RESULT_DIR / "summary.csv", index=False, encoding="utf-8-sig")
    return table


# ============================================================
# [8] 시각화 (visualize)
# ============================================================
BLUE, ORANGE, AQUA, YELLOW, MAGENTA = "#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac"
INK, SUB, GRID, GRAY = "#191919", "#666666", "#e6e6e6", "#9a9a9a"
HEAT = LinearSegmentedColormap.from_list("blue", ["#cce3fd", "#84b9f3", "#338ced", "#1757ac"])
COLORS = {"자카드": BLUE, "가중합 (a) 유클리드": ORANGE, "가중합 (b) 코사인": AQUA,
          "가중합 (c) 조합": YELLOW, "가중합 (c) 비율 제외": MAGENTA}


def setup_style():
    """한글이 깨지지 않도록 설치된 한글 폰트를 찾고 그래프 모양을 통일한다."""
    installed = {f.name for f in font_manager.fontManager.ttflist}
    for font in ("Apple SD Gothic Neo", "Malgun Gothic", "NanumGothic", "Noto Sans CJK KR"):
        if font in installed:
            plt.rcParams["font.family"] = font
            break
    plt.rcParams.update({
        "axes.unicode_minus": False, "figure.dpi": 150, "savefig.bbox": "tight",
        "axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": GRID,
        "axes.labelcolor": SUB, "xtick.color": SUB, "ytick.color": SUB, "text.color": INK,
        "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.7, "axes.axisbelow": True,
        "axes.titlesize": 12, "axes.titleweight": "bold", "axes.titlelocation": "left",
        "legend.frameon": False, "font.size": 10})


def save(fig, name):
    """그림을 figures 폴더에 저장하고 닫는다."""
    fig.savefig(FIGURE_DIR / f"{name}.png")
    plt.close(fig)


def fig_news_count(stage):
    """1. 일별 기사 수와 20거래일 이동평균 → 기사 수 비율을 쓴 이유 확인"""
    counts = stage["counts"][:PERIODS["최종"]["test"][1]]
    fig, ax = plt.subplots(figsize=(10, 4))
    ax.vlines(counts.index, 0, counts, color="#b6d5f8", lw=0.8, label="일별 기사 수")
    ax.plot(counts.rolling(COUNT_WINDOW, min_periods=1).mean(), color=BLUE, lw=2,
            label="20거래일 이동평균")
    ax.set(title="NVDA 일별 기사 수 (중복 제거 후)", ylabel="기사 수(개)")
    ax.set_ylim(0)
    ax.legend(loc="upper left")
    save(fig, "01_news_count")


def fig_df(stage):
    """2. 기준 기간에 가장 많은 날 등장한 단어 30개"""
    top = sorted(stage["df"].items(), key=lambda x: (-x[1], x[0]))[:30][::-1]
    fig, ax = plt.subplots(figsize=(8, 8))
    ax.barh([w for w, _ in top], [c for _, c in top], color=BLUE, height=0.7)
    ax.axvline(MIN_DF, color=INK, lw=1.2, ls="--")
    ax.annotate(f"제거 기준: DF {MIN_DF}일", (MIN_DF, 1), xycoords=("data", "axes fraction"),
                xytext=(4, 2), textcoords="offset points", color=SUB, fontsize=9)
    ax.grid(axis="y", visible=False)
    ax.set_title("기준 기간 DF 상위 30개 단어", pad=18)
    ax.set_xlabel("등장한 날 수(DF)")
    save(fig, "02_df_top30")


def fig_pca(wv):
    """3. 주요 단어 벡터를 2차원으로 줄여 비슷한 뜻끼리 모이는지 확인"""
    groups = {"상승 관련": ("surge jump rise record beat gain rally", BLUE, "o"),
              "하락 관련": ("fall drop plunge miss cut ban decline slump", ORANGE, "s"),
              "기술 관련": ("nvidia chip gpu ai semiconductor intel amd", AQUA, "^")}
    items = [(w, g) for g, (ws, _, _) in groups.items() for w in ws.split() if w in wv]
    pca = PCA(n_components=2, random_state=SEED)
    xy = pca.fit_transform(np.stack([wv[w] for w, _ in items]))
    fig, ax = plt.subplots(figsize=(8, 6))
    for g, (_, color, marker) in groups.items():
        idx = [i for i, (_, gg) in enumerate(items) if gg == g]
        ax.scatter(xy[idx, 0], xy[idx, 1], c=color, marker=marker, s=60, label=g,
                   edgecolors="white", linewidths=1.5)
    below = {"ai": (8, -14), "decline": (-4, -15)}  # 이웃 글자와 겹치는 단어는 점 아래에 적는다.
    for (w, _), (x, y) in zip(items, xy):
        ax.annotate(w, (x, y), xytext=below.get(w, (6, 4)),
                    textcoords="offset points", fontsize=9)
    r = pca.explained_variance_ratio_
    ax.set(title="주요 단어 벡터의 PCA 2차원 산점도",
           xlabel=f"제1주성분 (분산의 {r[0]:.0%})", ylabel=f"제2주성분 (분산의 {r[1]:.0%})")
    ax.legend()
    save(fig, "03_word_pca")


def picked(run, key):
    """예측 때 선택된 이웃들의 값만 모은다."""
    return np.take_along_axis(run[key], run["neighbors"], axis=1).ravel()


def fig_neighbor_similarity(runs):
    """4. 선택된 이웃의 유사도 분포 → 가중치가 실제로 차이를 만드는지 확인"""
    panels = [("자카드", "weights", "자카드 유사도", BLUE),
              ("가중합 (b) 코사인", "cosine", "코사인 유사도", AQUA),
              ("가중합 (c) 조합", "cosine", "코사인 유사도", YELLOW)]
    fig, axes = plt.subplots(1, 3, figsize=(12, 3.8))
    for ax, (m, key, label, color) in zip(axes, panels):
        v = picked(runs[m], key)
        ax.hist(v, bins=30, color=color, edgecolor="white", linewidth=0.8)
        ax.axvline(v.mean(), color=INK, lw=1.2, ls="--")
        ax.set(title=f"{m}\n평균 {v.mean():.3f}, 표준편차 {v.std():.3f}", xlabel=label)
    axes[0].set_ylabel("선택된 이웃 수")
    fig.tight_layout()
    save(fig, "04_neighbor_similarity")


def length_and_move(stage, price):
    """평가 기간의 하루 뉴스 벡터 길이와 다음 날 수익률 절댓값(%)을 구한다."""
    length = np.linalg.norm(day_vectors(stage, stage["test"]), axis=1)
    move = price["next_return"].reindex(stage["test"]).abs().to_numpy() * 100
    return length, move, float(np.corrcoef(length, move)[0, 1])


def fig_length_vs_move(stage, price):
    """5. 하루 뉴스 벡터 길이 vs 다음 날 수익률 절댓값"""
    length, move, corr = length_and_move(stage, price)
    fig, ax = plt.subplots(figsize=(7, 5))
    ax.scatter(length, move, s=26, color=BLUE, alpha=0.55, edgecolors="white", linewidths=0.5)
    ax.set(title=f"하루 뉴스 벡터 길이와 다음 날 변동 크기 (상관계수 {corr:.3f})",
           xlabel="하루 뉴스 벡터의 길이 (평가 기간)", ylabel="다음 날 수익률 절댓값(%)")
    ax.set_ylim(0)
    save(fig, "05_vector_length_vs_move")


def fig_validation(jac, wei):
    """6. 검증 정확도: 자카드는 N×k 히트맵, 가중합은 k별 선 그래프"""
    table = jac.pivot(index="N", columns="k", values="정확도") * 100
    fig, (ax, bx) = plt.subplots(1, 2, figsize=(13, 4.2))
    im = ax.imshow(table, cmap=HEAT, aspect="auto")
    mid = (table.to_numpy().min() + table.to_numpy().max()) / 2
    for i in range(len(N_LIST)):
        for j in range(len(K_LIST)):
            v = table.iloc[i, j]
            ax.text(j, i, f"{v:.1f}", ha="center", va="center", color="white" if v > mid else INK)
    ax.set(title="자카드 검증 정확도(%)", xlabel="k", ylabel="N")
    ax.set_xticks(range(len(K_LIST)), K_LIST)
    ax.set_yticks(range(len(N_LIST)), N_LIST)
    ax.grid(False)
    fig.colorbar(im, ax=ax)
    markers = dict(zip(WEIGHTED, "os^D"))
    for m, g in wei.groupby("방법", sort=False):
        # (a)와 (c)는 값이 같은 구간이 있어, 먼저 그리는 (a)를 굵게 해서 둘 다 보이게 한다.
        wide = m == "가중합 (a) 유클리드"
        bx.plot(range(len(K_LIST)), g["정확도"] * 100, color=COLORS[m], lw=6 if wide else 2,
                marker=markers[m], ms=11 if wide else 7, mec="white", label=m)
    bx.set_xticks(range(len(K_LIST)), K_LIST)
    bx.set(title="가중합 검증 정확도(%)", xlabel="k", ylabel="정확도(%)")
    bx.legend(loc="upper left", bbox_to_anchor=(1, 1))
    fig.tight_layout()
    save(fig, "06_validation")


def fig_accuracy(table):
    """7. 평가 기간 정확도 비교 (회색은 베이스라인)"""
    t = table.iloc[::-1]
    fig, ax = plt.subplots(figsize=(8, 4.2))
    ax.barh(t["방법"], t["정확도"] * 100, height=0.62,
            color=[BLUE if m in COLORS else GRAY for m in t["방법"]])
    for i, v in enumerate(t["정확도"] * 100):
        ax.text(1, i, f"{v:.1f}%", va="center", color="white", fontweight="bold")
    ax.axvline(50, color=INK, lw=1.2, ls="--")
    ax.annotate("50%", (50, 1), xycoords=("data", "axes fraction"), xytext=(4, 0),
                textcoords="offset points", color=SUB)
    ax.set_title("평가 기간(2022~2024.01) 정확도, 회색은 베이스라인", pad=16)
    ax.set(xlabel="정확도(%)", xlim=(0, 70))
    ax.grid(axis="y", visible=False)
    save(fig, "07_accuracy")


def fig_rolling(preds, label):
    """8. 60거래일 이동 정확도. 선이 겹치지 않게 방법마다 칸을 나눈다."""
    hit = preds.eq(pd.Series(label, index=preds.index), axis=0)
    roll = hit.rolling(60).mean() * 100
    fig, axes = plt.subplots(2, 3, figsize=(13, 6), sharex=True, sharey=True)
    for ax, m in zip(axes.flat, [*COLORS, "전날 방향"]):
        ax.plot(roll["항상 상승"], color="#c4c4c4", lw=1.6, label="항상 상승")
        ax.plot(roll[m], color=BLUE, lw=2, label="해당 방법")
        ax.axhline(50, color=INK, lw=0.9, ls="--")
        ax.set_title(m, fontsize=11)
        ax.tick_params(axis="x", rotation=30)
    axes[0, 0].legend(fontsize=9)
    for ax in axes[:, 0]:
        ax.set_ylabel("정확도(%)")
    fig.suptitle("예측한 날 60일 이동 정확도", x=0.01, ha="left", fontweight="bold")
    fig.tight_layout()
    save(fig, "08_rolling_accuracy")


def strategy_returns(stage, price, preds):
    """상승 예측이면 보유, 하락 예측이나 예측 없는 날은 현금. 거래 비용은 무시한다."""
    ret = price["next_return"].reindex(stage["test_all"])
    held = preds[list(COLORS)].reindex(stage["test_all"]).fillna(0)
    wealth = (1 + held.mul(ret, axis=0)).cumprod()
    wealth["단순 보유"] = (1 + ret).cumprod()
    return (wealth - 1) * 100


def fig_strategy(cum):
    """9. 예측을 따라 사고판 경우와 단순 보유의 누적 수익률 비교"""
    fig, ax = plt.subplots(figsize=(10, 5))
    ax.plot(cum["단순 보유"], color=INK, lw=2, ls="--", label=f"단순 보유 ({cum['단순 보유'].iloc[-1]:+.0f}%)")
    for m, color in COLORS.items():
        # (a)와 (c)의 예측이 같으면 선이 겹치므로 (a)를 굵게 그려 둘 다 보이게 한다.
        ax.plot(cum[m], color=color, lw=6 if m == "가중합 (a) 유클리드" else 2,
                label=f"{m} ({cum[m].iloc[-1]:+.0f}%)")
    ax.axhline(0, color=GRAY, lw=0.8)
    ax.set(title="예측을 따른 전략의 누적 수익률 (거래 비용 제외)", ylabel="누적 수익률(%)")
    ax.legend(loc="upper left")
    save(fig, "09_strategy")


# ============================================================
# [9] 해석용 예시와 보고서
# ============================================================
def write_examples(stage, price, runs, preds):
    """주가가 가장 크게 움직인 3일에 각 알고리즘이 무엇을 보고 예측했는지 정리한다."""
    move = price["next_return"].reindex(stage["test"])
    days = move.abs().nlargest(3).index.sort_values()
    arrow = lambda up: "상승" if up else "하락"
    show = lambda d: ", ".join(top_words(stage["tfidf"][d], 10))
    out = ["# 해석용 예시: 평가 기간 중 주가가 가장 크게 움직인 3일\n"]
    for day in days:
        row = stage["test"].get_loc(day)
        out += [f"## {day:%Y-%m-%d} → 다음 거래일 {move[day]:+.2%} ({arrow(move[day] > 0)})\n",
                f"- 기사 수: {stage['counts'][day]}개 (평소의 {stage['ratio'][day]:.2f}배)",
                f"- TF-IDF 상위 단어: {show(day)}\n"]
        for m, run in runs.items():
            pred = preds.loc[day, m]
            result = "적중" if pred == int(move[day] > 0) else "실패"
            out += [f"### {m}: {arrow(pred)} 예측, {result} (점수 {run['score'][row]:+.3f})\n",
                    "| 비슷한 날 | 가중치 | 다음 날 | 상위 단어 |", "|---|---|---|---|"]
            for j in run["neighbors"][row]:
                d = stage["base"][j]
                out.append(f"| {d:%Y-%m-%d} | {run['weights'][row, j]:.3f} | "
                           f"{arrow(stage['sign'][j] > 0)} | {show(d)} |")
            out.append("")
    text = "\n".join(out)
    (RESULT_DIR / "examples.md").write_text(text, encoding="utf-8")
    print(text)


def same_k_comparison(stage, params):
    """(c)에서 k를 똑같이 두고 기사 수 비율만 넣고 뺐을 때의 정확도를 비교한다."""
    k, cache = params["가중합 (c) 조합"]["k"], {}
    acc = [float((run_weighted(stage, m, k, cache)["pred"] == stage["label"]).mean())
           for m in ("가중합 (c) 조합", "가중합 (c) 비율 제외")]
    return k, acc


def write_report(stats, valid, final, wv, table, runs, price, cum):
    """보고서에 옮겨 적을 숫자를 한국어로 정리한다."""
    pct = lambda v: f"{v * 100:.1f}%"
    acc = table.set_index("방법")["정확도"]
    n = len(final["test"])
    k, (with_ratio, without) = same_k_comparison(final, {r["방법"]: r for _, r in table.iterrows()})
    out = ["# 보고서용 숫자 정리\n", "## 데이터 규모\n",
           f"- 8개 종목 뉴스: 원본 {sum(stats['원본 행 수'].values()):,}행 → "
           f"중복 제거 후 {sum(stats['중복 제거 후'].values()):,}행",
           f"- NVDA 뉴스: 원본 {stats['원본 행 수'][TARGET]:,}행 → "
           f"중복 제거 후 {stats['중복 제거 후'][TARGET]:,}행",
           f"- 단어 벡터 어휘 수: {len(wv):,}개 / DF {MIN_DF}일 이상 단어: {len(final['df']):,}개\n",
           "| 구간 | 거래일 | 사용한 날 | 뉴스가 없어 제외한 날 |", "|---|---|---|---|"]
    for s, part, title in ((valid, "base", "검증 설정의 기준 (2015~2019)"),
                           (valid, "test", "검증 (2020~2021)"),
                           (final, "base", "기준 (2015~2021)"),
                           (final, "test", "평가 (2022~2024.01)")):
        total = s[f"{part}_total"]
        out.append(f"| {title} | {total:,} | {len(s[part]):,} | {total - len(s[part]):,} |")
    out += ["\n## 선택된 파라미터와 정확도\n",
            "| 방법 | N | k | 검증 정확도 | 평가 정확도 | 항상 상승 대비 | 전날 방향 대비 |",
            "|---|---|---|---|---|---|---|"]
    cell = lambda v: "-" if pd.isna(v) else str(int(v))
    for _, r in table.iterrows():
        a, b = r["정확도"] - acc["항상 상승"], r["정확도"] - acc["전날 방향"]
        check = "-" if pd.isna(r["검증 정확도"]) else pct(r["검증 정확도"])
        out.append(f"| {r['방법']} | {cell(r['N'])} | {cell(r['k'])} | {check} | "
                   f"{pct(r['정확도'])} | {a * 100:+.1f}%p | {b * 100:+.1f}%p |")
    margin = 1.96 * math.sqrt(0.25 / n)
    _, _, corr = length_and_move(final, price)
    sim = {m: picked(runs[m], key) for m, key in
           (("자카드", "weights"), ("가중합 (b) 코사인", "cosine"), ("가중합 (c) 조합", "cosine"))}
    same = int((runs["가중합 (a) 유클리드"]["pred"] == runs["가중합 (c) 조합"]["pred"]).sum())
    base_ratio = final["ratio"][final["base"]]
    out += [f"\n평가한 날이 {n}일이므로 정확도에는 약 ±{margin * 100:.1f}%p의 우연 오차가 있다(95% 기준). "
            "이보다 작은 차이는 실력 차이라고 보기 어렵다.\n",
            "## 그 밖의 확인\n",
            f"- 기사 수 비율의 효과: (c)에서 k={k}로 똑같이 두면 비율 포함 {pct(with_ratio)}, "
            f"비율 제외 {pct(without)}",
            f"- (a)와 (c)의 예측이 같은 날: {n}일 중 {same}일. 두 방법은 같은 이웃을 고르고 가중치만 "
            "다르므로, k=1이면 예측이 항상 같다.",
            f"- 기사 수 비율의 범위(기준 기간): 중앙값 {base_ratio.median():.2f}, "
            f"최댓값 {base_ratio.max():.0f}. 기사가 드문 시기에는 비율이 크게 튄다.",
            f"- 하루 뉴스 벡터 길이와 다음 날 변동 크기의 상관계수: {corr:.3f}"]
    out += [f"- {m}에서 선택된 이웃의 유사도: 평균 {v.mean():.3f}, 표준편차 {v.std():.3f}"
            for m, v in sim.items()]
    out += ["\n## 전략 적용 결과 (거래 비용 제외)\n", "| 전략 | 누적 수익률 |", "|---|---|"]
    out += [f"| {m} | {v:+.1f}% |" for m, v in cum.iloc[-1].items()]
    (RESULT_DIR / "report_numbers.md").write_text("\n".join(out) + "\n", encoding="utf-8")


# ============================================================
# [10] 전체 실행 (main)
# ============================================================
def main():
    """데이터 준비 → 임베딩 → 파라미터 선택 → 최종 평가 → 그래프 순서로 실행한다."""
    for folder in (RAW_DIR, CACHE_DIR, RESULT_DIR, FIGURE_DIR):
        folder.mkdir(parents=True, exist_ok=True)
    np.random.seed(SEED)

    print("[1/5] 주가와 뉴스 준비")
    price = load_price()
    articles, stats = prepare_articles(price.index)

    print("[2/5] 단어 임베딩 학습과 점검")
    ends = [PERIODS["검증"]["base"][1], PERIODS["최종"]["base"][1]]
    with ProcessPoolExecutor(2) as pool:  # 서로 독립인 두 모델을 동시에 학습
        wv_valid, wv_final = pool.map(train_embedding, ends)
    check_embedding(wv_final)

    print("[3/5] 검증 기간으로 파라미터 선택")
    valid = build_stage("검증", articles, price, wv_valid)
    params, jac, wei = select_parameters(valid)
    for m, p in params.items():
        print(f"  {m}: " + ", ".join(f"{a}={b:.1%}" if a == "검증" else f"{a}={b}"
                                     for a, b in p.items()))

    print("[4/5] 평가 기간 최종 평가")
    final = build_stage("최종", articles, price, wv_final)
    runs, preds = evaluate_final(final, price, params)
    table = summarize(preds, final["label"], params)
    print(f"  제외한 날: {final['test_total'] - len(final['test'])}일 / {final['test_total']}일")
    print(table[["방법", "N", "k", "정확도", "상승 정밀도", "상승 재현율"]].round(3).to_string(index=False))

    print("[5/5] 그래프와 보고서 저장")
    setup_style()
    cum = strategy_returns(final, price, preds)
    fig_news_count(final)
    fig_df(final)
    fig_pca(wv_final)
    fig_neighbor_similarity(runs)
    fig_length_vs_move(final, price)
    fig_validation(jac, wei)
    fig_accuracy(table)
    fig_rolling(preds, final["label"])
    fig_strategy(cum)
    write_examples(final, price, runs, preds)
    write_report(stats, valid, final, wv_final, table, runs, price, cum)
    print("완료: results/ 와 figures/ 폴더를 확인하세요.")


if __name__ == "__main__":
    main()
