# TradePilot 유튜브 광고 만들기

원본 `../TradePilot_시연영상_최종.mp4`는 읽기만 하고, 결과는 `../TradePilot_유튜브광고_2026-12-15.mp4`로 따로 만든다.

| 파일 | 하는 일 |
|---|---|
| `script.json` | 광고 대본(읽을 문장 `say`, 화면 자막 `cap`), 목소리 `ko-KR-HyunsuMultilingualNeural` |
| `tts.py` | 대본 → 줄마다 mp3 + 단어 시각(json). edge-tts 사용(대본 문장이 Microsoft 음성 서비스로 전송됨) |
| `sfx.py` | 효과음 직접 합성(외부 음원 없음) |
| `build.py` | 영상 합성: 도입 모션그래픽(22.8초) → 시연(원본 자막을 새 자막으로 덮음, 강조 테두리·확대창·분석 시간 칩) → 마무리 카드 |
| `mix.py` | 배경음악 합성 + 음성 후처리(EQ·압축·작은 울림) + 효과음 + 덕킹 |

순서 (작업 폴더 `TP_WORK`, 기본은 스크래치패드):

```
python tts.py script.json <TP_WORK>/vo
python sfx.py <TP_WORK>/sfx
python build.py plan
python build.py render        # 소리 없는 영상
python mix.py                 # ad_mix.wav
# ffmpeg loudnorm 2단계(-14 LUFS, -1 dBTP) 후 영상과 합치기(-c:v copy, AAC 320k)
```

- 화질: 원본과 같은 2552×1182, 60fps, x264 crf 12(원본보다 높은 비트레이트).
- 자막 막대 가림 위치는 `segs.json`(원본 자막 검출 결과)과 `build.py`의 `OLD` 목록으로 정한다.
