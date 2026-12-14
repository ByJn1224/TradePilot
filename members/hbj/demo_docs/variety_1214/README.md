# 회사가 다양한 시험 문서 (12-14)

ws157 `data/company_docs_v2_en`(Hugging Face Company-document-dataset-v2, Apache-2.0)에서 1쪽짜리 영문 문서를 **보낸 회사마다 1건씩** 골랐다.
송장은 26곳 전부, 발주서는 17곳 전부다(데이터에 있는 회사가 이게 전부다). 고른 스크립트는 `pick_variety.py`(ws157에서 실행)다.

**날짜를 바꾼 사본**: `C:\Users\user\Desktop\샘플데이터`(43건과 `목록.md`). `redate_variety.py`로 만들었다. 문서 안의 날짜를 모두 같은 일수만큼 옮겨 발표일 2026-12-17 기준으로 주 기한(결제 기한·납기)이 지남·오늘·임박·여유로 골고루 나오게 했다(12-14에 처음엔 12-14 기준으로 만들었다가 3일 늦춤. `python redate_variety.py <원본> <meta> <출력> 2026-12-17`). 문서 번호 안의 옛 네 자리 연도도 새 발행 연도로 바꿨다. 글꼴은 DejaVu는 같은 글꼴, Liberation Sans는 폭이 같은 Arial로 다시 쓰고, 칸을 넘치면 글자를 조금 줄였다. 칸 정답(라벨)은 바꾸지 않았으니 평가에는 쓰지 않는다.

- 고른 기준: 품목 2~6개, 송장은 송금 계좌가 있는 것, 레이아웃 4종 돌아가며, 상대 회사가 겹치지 않게, 금액 300 이상 우선
- 주의: 발행일이 2009~2025년이라 기한은 모두 지난 것으로 나온다. 시연 문서 허용 목록에 없어서 보관함에는 저장되지 않는다.
- 주의: 음악 회사 송장은 원래 데이터가 개인 손님의 곡 구매라 금액이 1~6달러다.
- 학습 데이터(train)에서 고른 문서가 섞여 있다(train 35, validation 5, test 3).

| 종류 | 파일 | 보낸 회사 | 업종 | 나라 | 레이아웃 | 품목 | 금액 | 발행일 | 받는 쪽 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 송장 | `INV_atlas-cycles-plc_4d949c.pdf` | Atlas Cycles PLC | 자전거 | 영국 | classic | 2 | GBP 526.82 | 2025-02-24 | Bonnie Deng |
| 송장 | `INV_atlas-records-inc_504c5c.pdf` | Atlas Records Inc. | 음악 | 미국 | modern | 6 | USD 5.94 | 2013-01-30 | François Tremblay |
| 송장 | `INV_boreal-audio-plc_232780.pdf` | Boreal Audio PLC | 음악 | 영국 | classic | 3 | GBP 2.34 | 2013-11-08 | Diego Gutiérrez |
| 송장 | `INV_boreal-components-co_2083fd.pdf` | Boreal Components Co. | 자전거 | 미국 | letterhead | 3 | USD 2715.35 | 2025-01-01 | Veronica Kapoor |
| 송장 | `INV_boreal-wholesale-ltd_978b57.pdf` | Boreal Wholesale Ltd | 식품 | 영국 | letterhead | 5 | GBP 2439.52 | 2012-11-23 | Comércio Mineiro |
| 송장 | `INV_cobalt-wholesale-ltd_998ca4.pdf` | Cobalt Wholesale Ltd | 식품 | 영국 | modern | 5 | GBP 2296.20 | 2023-03-13 | Frankenversand |
| 송장 | `INV_delta-sports-co-ltd_b960ee.pdf` | Delta Sports & Co. Ltd | 자전거 | 영국 | classic | 3 | GBP 483.58 | 2024-07-17 | Lydia Chandra |
| 송장 | `INV_granite-merchants-llc_3ad286.pdf` | Granite Merchants LLC | 식품 | 미국 | sidebar | 4 | USD 3502.00 | 2017-10-29 | Königlich Essen |
| 송장 | `INV_harbor-beats-llc_30552f.pdf` | Harbor Beats LLC | 음악 | 미국 | classic | 6 | USD 5.94 | 2009-05-07 | Wyatt Girard |
| 송장 | `INV_harbor-velo-co_ca0d83.pdf` | Harbor Velo Co. | 자전거 | 미국 | modern | 3 | USD 2651.42 | 2025-06-01 | Kelli Wu |
| 송장 | `INV_iris-distribution-inc_323706.pdf` | Iris Distribution Inc. | 식품 | 미국 | classic | 5 | USD 4096.09 | 2018-06-14 | Maison Dewey |
| 송장 | `INV_iris-sports-corp_e65a9b.pdf` | Iris Sports Corp. | 자전거 | 미국 | modern | 4 | USD 650.80 | 2024-06-18 | Caitlin Bell |
| 송장 | `INV_iris-wheelworks-llc_5d5a37.pdf` | Iris Wheelworks LLC | 자전거 | 미국 | sidebar | 4 | USD 1313.25 | 2025-02-15 | Lucas Richardson |
| 송장 | `INV_juniper-bikes-plc_7b2fbd.pdf` | Juniper Bikes PLC | 자전거 | 영국 | letterhead | 3 | GBP 2149.17 | 2024-10-15 | Chloe Bryant |
| 송장 | `INV_juniper-merchants-inc_cf28e5.pdf` | Juniper Merchants Inc. | 식품 | 미국 | sidebar | 3 | USD 1013.31 | 2022-10-21 | Folk och fä HB |
| 송장 | `INV_keystone-music-co-ltd_4c3a13.pdf` | Keystone Music & Co. Ltd | 음악 | 영국 | classic | 2 | GBP 1.56 | 2012-10-27 | Luís Gonçalves |
| 송장 | `INV_lumen-media-corp_d02cc3.pdf` | Lumen Media Corp. | 음악 | 미국 | letterhead | 4 | USD 3.96 | 2012-06-26 | Julia Barnett |
| 송장 | `INV_meridian-components-co-ltd_dffbd4.pdf` | Meridian Components & Co. Ltd | 자전거 | 영국 | sidebar | 4 | GBP 2093.75 | 2024-07-21 | Donald Chandra |
| 송장 | `INV_quarry-foods-plc_41bb07.pdf` | Quarry Foods PLC | 식품 | 영국 | letterhead | 3 | GBP 3887.32 | 2021-12-13 | Vaffeljernet |
| 송장 | `INV_quarry-music-llc_764a16.pdf` | Quarry Music LLC | 음악 | 미국 | sidebar | 2 | USD 1.98 | 2011-08-20 | Puja Srivastava |
| 송장 | `INV_quarry-recordings-plc_631ee9.pdf` | Quarry Recordings PLC | 음악 | 영국 | modern | 5 | GBP 3.90 | 2011-11-26 | Daan Peeters |
| 송장 | `INV_summit-partners-ltd_c55f02.pdf` | Summit Partners Ltd | 식품 | 영국 | classic | 5 | GBP 1406.09 | 2016-12-04 | Wellington Importadora |
| 송장 | `INV_union-foods-corp_1f060b.pdf` | Union Foods Corp. | 식품 | 미국 | classic | 5 | USD 4355.61 | 2013-03-24 | Blondesddsl père et fils |
| 송장 | `INV_union-sound-corp_ff9465.pdf` | Union Sound Corp. | 음악 | 미국 | sidebar | 6 | USD 5.94 | 2013-04-02 | Dan Miller |
| 송장 | `INV_vantage-outdoor-corp_b3d985.pdf` | Vantage Outdoor Corp. | 자전거 | 미국 | modern | 2 | USD 2538.49 | 2025-01-30 | Warren Raje |
| 송장 | `INV_zenith-audio-plc_f4b1f7.pdf` | Zenith Audio PLC | 음악 | 영국 | modern | 6 | GBP 4.68 | 2013-03-02 | Marc Dubois |
| 발주서 | `PO_atlas-cycles-plc_95e3e8.pdf` | Atlas Cycles PLC | 자전거 | 영국 | classic | 2 | GBP 24741.62 | 2025-06-03 | Hill's Bicycle Service |
| 발주서 | `PO_boreal-components-co_8d47f3.pdf` | Boreal Components Co. | 자전거 | 미국 | letterhead | 3 | USD 8428.92 | 2025-07-26 | Compete, Inc. |
| 발주서 | `PO_boreal-wholesale-ltd_d5b67b.pdf` | Boreal Wholesale Ltd | 식품 | 영국 | letterhead | 3 | GBP 966.47 | 2015-08-09 | Formaggi Fortini s.r.l. |
| 발주서 | `PO_cobalt-wholesale-ltd_6a9f79.pdf` | Cobalt Wholesale Ltd | 식품 | 영국 | modern | 3 | GBP 1664.04 | 2017-11-23 | Norske Meierier |
| 발주서 | `PO_delta-sports-co-ltd_c10df2.pdf` | Delta Sports & Co. Ltd | 자전거 | 영국 | classic | 3 | GBP 18554.36 | 2024-12-04 | Custom Frames, Inc. |
| 발주서 | `PO_granite-merchants-llc_4a61af.pdf` | Granite Merchants LLC | 식품 | 미국 | sidebar | 3 | USD 2994.80 | 2021-04-19 | G'day, Mate |
| 발주서 | `PO_harbor-velo-co_801037.pdf` | Harbor Velo Co. | 자전거 | 미국 | modern | 4 | USD 525.26 | 2024-09-01 | Cruger Bike Company |
| 발주서 | `PO_iris-distribution-inc_cbe255.pdf` | Iris Distribution Inc. | 식품 | 미국 | classic | 2 | USD 1133.38 | 2013-10-08 | PB Knäckebröd AB |
| 발주서 | `PO_iris-sports-corp_6e7b97.pdf` | Iris Sports Corp. | 자전거 | 미국 | modern | 5 | USD 655.01 | 2024-09-28 | Norstan Bike Hut |
| 발주서 | `PO_iris-wheelworks-llc_779cd1.pdf` | Iris Wheelworks LLC | 자전거 | 미국 | sidebar | 3 | USD 64846.98 | 2025-07-25 | Proseware, Inc. |
| 발주서 | `PO_juniper-bikes-plc_f315af.pdf` | Juniper Bikes PLC | 자전거 | 영국 | letterhead | 2 | GBP 29780.16 | 2024-08-04 | Chicago City Saddles |
| 발주서 | `PO_juniper-merchants-inc_cf4e67.pdf` | Juniper Merchants Inc. | 식품 | 미국 | sidebar | 2 | USD 2695.43 | 2013-06-12 | Grandma Kelly's Homestead |
| 발주서 | `PO_meridian-components-co-ltd_f89b42.pdf` | Meridian Components & Co. Ltd | 자전거 | 영국 | sidebar | 2 | GBP 24699.28 | 2024-08-25 | Competition Bike Training Systems |
| 발주서 | `PO_quarry-foods-plc_0212c0.pdf` | Quarry Foods PLC | 식품 | 영국 | letterhead | 2 | GBP 2002.86 | 2019-05-31 | Aux joyeux ecclésiastiques |
| 발주서 | `PO_summit-partners-ltd_1bdafb.pdf` | Summit Partners Ltd | 식품 | 영국 | classic | 3 | GBP 1675.29 | 2017-12-08 | Svensk Sjöföda AB |
| 발주서 | `PO_union-foods-corp_cc3109.pdf` | Union Foods Corp. | 식품 | 미국 | classic | 2 | USD 1640.20 | 2020-04-13 | Heli Süßwaren GmbH & Co. KG |
| 발주서 | `PO_vantage-outdoor-corp_693bfc.pdf` | Vantage Outdoor Corp. | 자전거 | 미국 | modern | 2 | USD 309.15 | 2025-05-08 | Leaf River Terrain |
