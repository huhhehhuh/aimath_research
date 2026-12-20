# 해석용 예시: 평가 기간 중 주가가 가장 크게 움직인 3일

## 2022-11-09 → 다음 거래일 +14.33% (상승)

- 기사 수: 7개 (평소의 2.09배)
- TF-IDF 상위 단어: contract, k, representative, export, committee, party, strike, senator, sweep, option

### 자카드: 하락 예측, 실패 (점수 -0.290)

| 비슷한 날 | 가중치 | 다음 날 | 상위 단어 |
|---|---|---|---|
| 2021-12-29 | 0.290 | 하락 | contract, k, party, strike, sweep, call, option, bearish, today, short |
| 2021-10-08 | 0.290 | 하락 | contract, k, party, strike, option, today, bearish, expire, call, open |
| 2021-10-05 | 0.290 | 상승 | contract, party, k, strike, put, option, today, expire, sweep, receive |

### 가중합 (a) 유클리드: 상승 예측, 적중 (점수 +0.537)

| 비슷한 날 | 가중치 | 다음 날 | 상위 단어 |
|---|---|---|---|
| 2021-09-30 | 0.537 | 상승 | contract, party, k, strike, yield, today, option, expire, put, bond |

### 가중합 (b) 코사인: 상승 예측, 적중 (점수 +1.958)

| 비슷한 날 | 가중치 | 다음 날 | 상위 단어 |
|---|---|---|---|
| 2021-08-25 | 0.985 | 하락 | contract, k, party, sweep, strike, alibaba, today, pfizer, option, expire |
| 2021-09-30 | 0.985 | 상승 | contract, party, k, strike, yield, today, option, expire, put, bond |
| 2021-08-23 | 0.984 | 하락 | contract, k, party, feed, tesla, strike, sweep, call, today, delta |
| 2021-09-15 | 0.984 | 하락 | contract, k, party, delivery, strike, today, fee, option, expire, cpi |
| 2021-10-06 | 0.983 | 상승 | contract, debt, k, party, strike, vinh, sweep, pullback, option, ratio |
| 2021-08-19 | 0.982 | 상승 | contract, quarterly, k, party, per, strike, earnings, revenue, today, roce |
| 2021-07-20 | 0.981 | 상승 | contract, strike, k, party, option, green, split, today, monday, put |
| 2021-08-17 | 0.981 | 하락 | contract, k, party, strike, today, vix, bearish, option, call, sweep |
| 2021-06-23 | 0.981 | 상승 | contract, k, party, strike, caso, singapore, doordash, sweep, option, today |
| 2021-08-11 | 0.980 | 상승 | contract, k, party, strike, today, might, call, option, expire, sweep |

### 가중합 (c) 조합: 상승 예측, 적중 (점수 +0.985)

| 비슷한 날 | 가중치 | 다음 날 | 상위 단어 |
|---|---|---|---|
| 2021-09-30 | 0.985 | 상승 | contract, party, k, strike, yield, today, option, expire, put, bond |

### 가중합 (c) 비율 제외: 상승 예측, 적중 (점수 +5.834)

| 비슷한 날 | 가중치 | 다음 날 | 상위 단어 |
|---|---|---|---|
| 2021-08-23 | 0.984 | 하락 | contract, k, party, feed, tesla, strike, sweep, call, today, delta |
| 2021-09-30 | 0.985 | 상승 | contract, party, k, strike, yield, today, option, expire, put, bond |
| 2021-08-25 | 0.985 | 하락 | contract, k, party, sweep, strike, alibaba, today, pfizer, option, expire |
| 2021-10-06 | 0.983 | 상승 | contract, debt, k, party, strike, vinh, sweep, pullback, option, ratio |
| 2021-08-19 | 0.982 | 상승 | contract, quarterly, k, party, per, strike, earnings, revenue, today, roce |
| 2021-09-15 | 0.984 | 하락 | contract, k, party, delivery, strike, today, fee, option, expire, cpi |
| 2021-07-20 | 0.981 | 상승 | contract, strike, k, party, option, green, split, today, monday, put |
| 2021-08-17 | 0.981 | 하락 | contract, k, party, strike, today, vix, bearish, option, call, sweep |
| 2021-10-01 | 0.980 | 하락 | contract, k, coffee, party, strike, option, feed, yield, sweep, today |
| 2021-12-07 | 0.977 | 하락 | insider, aluminum, steel, reliance, schneider, sit, hammer, total, walmart, option |
| 2021-08-11 | 0.980 | 상승 | contract, k, party, strike, today, might, call, option, expire, sweep |
| 2021-06-23 | 0.981 | 상승 | contract, k, party, strike, caso, singapore, doordash, sweep, option, today |
| 2021-09-29 | 0.975 | 상승 | contract, k, yield, party, strike, today, call, bearish, sweep, crude |
| 2020-11-05 | 0.972 | 상승 | techcrunch, etf, contribution, political, democratic, startup, democrat, election, spokesperson, wynn |
| 2021-12-01 | 0.974 | 상승 | k, whale, sit, decide, variant, detect, forum, volume, interest, currently |
| 2021-09-20 | 0.976 | 상승 | contract, k, party, strike, today, arya, option, sweep, expire, reiterate |
| 2021-07-30 | 0.974 | 상승 | tsmc, march, option, penn, contract, unusual, activity, strike, underlie, disney |
| 2021-04-13 | 0.978 | 하락 | contract, k, party, strike, sweep, option, today, call, expire, arm |
| 2021-08-20 | 0.971 | 상승 | contract, quarter, k, ago, week, low, rat, strike, period, party |
| 2021-08-18 | 0.971 | 상승 | tsmc, taper, feed, gasoline, wmt, cisco, option, crude, gas, iam |

## 2023-02-22 → 다음 거래일 +14.02% (상승)

- 기사 수: 4개 (평소의 2.00배)
- TF-IDF 상위 단어: duty, activision, deal, eu, blizzard, microsoft, franchise, hear, regulator, nintendo

### 자카드: 하락 예측, 실패 (점수 -0.110)

| 비슷한 날 | 가중치 | 다음 날 | 상위 단어 |
|---|---|---|---|
| 2019-01-02 | 0.081 | 하락 | fortnite, epic, royale, turtle, style, duty, beach, battle, tencent, toy |
| 2017-07-28 | 0.081 | 하락 | switch, tv, nintendo, stream, cord, legislation, car, munster, creativecommons, video |
| 2021-09-29 | 0.053 | 상승 | contract, k, yield, party, strike, today, call, bearish, sweep, crude |

### 가중합 (a) 유클리드: 하락 예측, 실패 (점수 -0.527)

| 비슷한 날 | 가중치 | 다음 날 | 상위 단어 |
|---|---|---|---|
| 2017-04-07 | 0.527 | 하락 | hari, goldman, adviser, link, jazz, unprecedented, takeover, yelp, claim, amd |

### 가중합 (b) 코사인: 상승 예측, 적중 (점수 +5.882)

| 비슷한 날 | 가중치 | 다음 날 | 상위 단어 |
|---|---|---|---|
| 2019-01-17 | 0.982 | 상승 | jan, holiday, cook, sector, payment, ixt, blend, consumer, digital, adp |
| 2018-01-16 | 0.981 | 상승 | fiat, vehicle, washington, electrification, ai, snap, ford, percent, facebook, chrysler |
| 2017-05-18 | 0.980 | 상승 | presentation, hees, van, seymore, marc, ryzen, ditch, amd, downgrade, vega |
| 2017-04-07 | 0.980 | 하락 | hari, goldman, adviser, link, jazz, unprecedented, takeover, yelp, claim, amd |
| 2018-05-07 | 0.980 | 상승 | impinj, job, wage, transportation, might, percent, moore, microchip, drone, topic |
| 2017-01-03 | 0.980 | 상승 | tweet, citron, kate, leave, rat, underperform, freeport, mcmoran, percent, russian |
| 2020-05-26 | 0.979 | 하락 | ampere, coronavirus, thursday, triangle, reopen, mellanox, house, tension, center, data |
| 2018-02-06 | 0.979 | 상승 | dis, continental, feb, q, yoy, fiscal, premarket, hour, disney, self |
| 2017-10-27 | 0.979 | 상승 | dick, twitter, et, everybody, minneapolis, rotation, link, think, quarter, tax |
| 2016-12-28 | 0.979 | 상승 | percent, pick, oneok, top, synergy, gold, regional, index, year, manufacture |

### 가중합 (c) 조합: 하락 예측, 실패 (점수 -0.980)

| 비슷한 날 | 가중치 | 다음 날 | 상위 단어 |
|---|---|---|---|
| 2017-04-07 | 0.980 | 하락 | hari, goldman, adviser, link, jazz, unprecedented, takeover, yelp, claim, amd |

### 가중합 (c) 비율 제외: 상승 예측, 적중 (점수 +7.833)

| 비슷한 날 | 가중치 | 다음 날 | 상위 단어 |
|---|---|---|---|
| 2018-01-16 | 0.981 | 상승 | fiat, vehicle, washington, electrification, ai, snap, ford, percent, facebook, chrysler |
| 2019-01-17 | 0.982 | 상승 | jan, holiday, cook, sector, payment, ixt, blend, consumer, digital, adp |
| 2017-04-07 | 0.980 | 하락 | hari, goldman, adviser, link, jazz, unprecedented, takeover, yelp, claim, amd |
| 2017-05-18 | 0.980 | 상승 | presentation, hees, van, seymore, marc, ryzen, ditch, amd, downgrade, vega |
| 2018-05-07 | 0.980 | 상승 | impinj, job, wage, transportation, might, percent, moore, microchip, drone, topic |
| 2017-01-03 | 0.980 | 상승 | tweet, citron, kate, leave, rat, underperform, freeport, mcmoran, percent, russian |
| 2016-12-28 | 0.979 | 상승 | percent, pick, oneok, top, synergy, gold, regional, index, year, manufacture |
| 2017-10-27 | 0.979 | 상승 | dick, twitter, et, everybody, minneapolis, rotation, link, think, quarter, tax |
| 2018-02-06 | 0.979 | 상승 | dis, continental, feb, q, yoy, fiscal, premarket, hour, disney, self |
| 2020-05-26 | 0.979 | 하락 | ampere, coronavirus, thursday, triangle, reopen, mellanox, house, tension, center, data |
| 2019-03-13 | 0.979 | 하락 | percent, close, mellanox, might, monday, faangs, climb, plane, accretive, rise |
| 2016-11-15 | 0.978 | 상승 | percent, yahoo, republican, steel, sage, trump, crowd, et, crbp, siemens |
| 2017-05-09 | 0.979 | 상승 | buffett, warren, berkshire, derrick, sequential, desktop, quarter, crest, hell, eva |
| 2019-03-15 | 0.979 | 하락 | orcl, ba, might, faangs, brexit, oracle, spx, wednesday, parliament, max |
| 2021-07-19 | 0.979 | 하락 | ark, thursday, feed, yield, yesterday, option, coinbase, amc, contract, tsmc |
| 2017-10-12 | 0.977 | 상승 | et, tell, pharmacy, federal, reserve, explain, auction, link, johnson, everything |
| 2018-11-05 | 0.977 | 하락 | rome, productivity, might, percent, feed, job, iphone, seem, meet, gain |
| 2019-04-18 | 0.978 | 상승 | might, nflx, feed, slightly, survey, tuesday, unh, bank, seem, slow |
| 2021-01-04 | 0.977 | 상승 | tesla, etsy, nio, employee, coronavirus, genius, cruise, covid, vaccine, electric |
| 2017-06-12 | 0.977 | 상승 | zacks, citron, ad, free, analysis, leave, youtube, short, percent, pre |

## 2023-05-24 → 다음 거래일 +24.37% (상승)

- 기사 수: 11개 (평소의 1.61배)
- TF-IDF 상위 단어: contract, k, meta, option, party, strike, today, sweep, putnam, put

### 자카드: 하락 예측, 실패 (점수 -0.481)

| 비슷한 날 | 가중치 | 다음 날 | 상위 단어 |
|---|---|---|---|
| 2021-07-12 | 0.481 | 하락 | contract, strike, k, party, option, call, expire, sweep, today, unusual |
| 2021-10-08 | 0.429 | 하락 | contract, k, party, strike, option, today, bearish, expire, call, open |
| 2021-10-05 | 0.429 | 상승 | contract, party, k, strike, put, option, today, expire, sweep, receive |

### 가중합 (a) 유클리드: 하락 예측, 실패 (점수 -0.630)

| 비슷한 날 | 가중치 | 다음 날 | 상위 단어 |
|---|---|---|---|
| 2021-10-01 | 0.630 | 하락 | contract, k, coffee, party, strike, option, feed, yield, sweep, today |

### 가중합 (b) 코사인: 상승 예측, 적중 (점수 +1.980)

| 비슷한 날 | 가중치 | 다음 날 | 상위 단어 |
|---|---|---|---|
| 2021-10-06 | 0.993 | 상승 | contract, debt, k, party, strike, vinh, sweep, pullback, option, ratio |
| 2021-08-25 | 0.991 | 하락 | contract, k, party, sweep, strike, alibaba, today, pfizer, option, expire |
| 2021-09-30 | 0.991 | 상승 | contract, party, k, strike, yield, today, option, expire, put, bond |
| 2021-07-20 | 0.990 | 상승 | contract, strike, k, party, option, green, split, today, monday, put |
| 2021-04-13 | 0.990 | 하락 | contract, k, party, strike, sweep, option, today, call, expire, arm |
| 2021-08-23 | 0.989 | 하락 | contract, k, party, feed, tesla, strike, sweep, call, today, delta |
| 2021-06-23 | 0.989 | 상승 | contract, k, party, strike, caso, singapore, doordash, sweep, option, today |
| 2021-10-01 | 0.989 | 하락 | contract, k, coffee, party, strike, option, feed, yield, sweep, today |
| 2021-08-19 | 0.988 | 상승 | contract, quarterly, k, party, per, strike, earnings, revenue, today, roce |
| 2021-09-20 | 0.988 | 상승 | contract, k, party, strike, today, arya, option, sweep, expire, reiterate |

### 가중합 (c) 조합: 하락 예측, 실패 (점수 -0.989)

| 비슷한 날 | 가중치 | 다음 날 | 상위 단어 |
|---|---|---|---|
| 2021-10-01 | 0.989 | 하락 | contract, k, coffee, party, strike, option, feed, yield, sweep, today |

### 가중합 (c) 비율 제외: 상승 예측, 적중 (점수 +3.930)

| 비슷한 날 | 가중치 | 다음 날 | 상위 단어 |
|---|---|---|---|
| 2021-10-06 | 0.993 | 상승 | contract, debt, k, party, strike, vinh, sweep, pullback, option, ratio |
| 2021-08-25 | 0.991 | 하락 | contract, k, party, sweep, strike, alibaba, today, pfizer, option, expire |
| 2021-09-30 | 0.991 | 상승 | contract, party, k, strike, yield, today, option, expire, put, bond |
| 2021-07-20 | 0.990 | 상승 | contract, strike, k, party, option, green, split, today, monday, put |
| 2021-08-23 | 0.989 | 하락 | contract, k, party, feed, tesla, strike, sweep, call, today, delta |
| 2021-08-19 | 0.988 | 상승 | contract, quarterly, k, party, per, strike, earnings, revenue, today, roce |
| 2021-10-01 | 0.989 | 하락 | contract, k, coffee, party, strike, option, feed, yield, sweep, today |
| 2021-06-23 | 0.989 | 상승 | contract, k, party, strike, caso, singapore, doordash, sweep, option, today |
| 2021-12-07 | 0.986 | 하락 | insider, aluminum, steel, reliance, schneider, sit, hammer, total, walmart, option |
| 2021-09-15 | 0.988 | 하락 | contract, k, party, delivery, strike, today, fee, option, expire, cpi |
| 2021-08-17 | 0.986 | 하락 | contract, k, party, strike, today, vix, bearish, option, call, sweep |
| 2021-09-20 | 0.988 | 상승 | contract, k, party, strike, today, arya, option, sweep, expire, reiterate |
| 2021-04-13 | 0.990 | 하락 | contract, k, party, strike, sweep, option, today, call, expire, arm |
| 2021-12-22 | 0.985 | 상승 | k, brown, whale, ubs, volume, option, sweep, arcuri, moat, timothy |
| 2021-08-11 | 0.986 | 상승 | contract, k, party, strike, today, might, call, option, expire, sweep |
| 2021-12-14 | 0.984 | 상승 | k, currently, sit, option, decide, whale, volume, apple, interest, maintain |
| 2021-09-29 | 0.980 | 상승 | contract, k, yield, party, strike, today, call, bearish, sweep, crude |
| 2021-11-26 | 0.980 | 상승 | forum, k, cramer, sit, option, decide, whale, interest, palantir, volume |
| 2021-12-01 | 0.980 | 상승 | k, whale, sit, decide, variant, detect, forum, volume, interest, currently |
| 2021-07-22 | 0.986 | 하락 | contract, k, trillion, strike, party, option, call, tencent, expire, today |
