# DAW 없이 어쿠스틱 악기 사용하기

## 새 곡을 바로 시작할 때

[악보 작성 예시](acoustic_check.py)에서는 첫 8초에 손으로 뜯는 나일론 기타, 뒤 8초에 업라이트 피아노와 스틸 기타를 배치했다.

| ID | 먼저 시도할 용도 | 연주 범위와 설정 |
|---|---|---|
| `sfz:finger` | 부드러운 선율, 분산화음 | 나일론 기타 손가락 연주. MIDI 40~83 |
| `sfz:nylon` | 강세에 따라 탄현이 바뀌는 선율 | MIDI 40~83. 손가락에서 약한 피크, 강한 피크로 넘어간다. |
| `sfz:steel` | 리듬 코드, 밝은 분산화음 | MIDI 40~84. 강약 구간 1~48, 49~96, 97~127 |
| `sfz:meta_piano` | 짧은 피아노 응답과 주선율 | 업라이트 MIDI 21~108. 4단계 강약 녹음을 섞으며 페달은 CC64 |
| `sfz:rhodes` | 일렉트릭 피아노 반주와 선율 | jRhodes3d Mono, MIDI 21~108. 강약에 따라 녹음을 섞는다. sfizz 1.2.3에서는 CC64를 켜고 끄는 방식으로 쓰고 반페달은 피한다. |
| `sfz:gogodze` | 작은 스틱 드럼 세트 | 킥 36, 스네어 계열 37/38/40, 탐 41/43/45, 하이햇 42/44/46. 46은 CC4로 개방 정도를 조절한다. 크래시와 라이드는 없다. |
| `sfz:handperc` | 잔잔한 리듬, 필인 | 탬버린 54와 55/56, 봉고 60/61과 뮤트 65/66, 콩가 계열 62~64, 카바사 69, 셰이커 70/71, 72/73, 74/75 |

우쿨렐레는 기본 SoundFont의 Ukulele(`default 8:24`)를 사용한다. FreePats 우쿨렐레는 녹음 잡음이 들려 제외했다. Tine Electric Piano(`default 0:4`)는 우쿨렐레와 같은 MS Basic 파일에 들어 있다. 일렉트릭 피아노에는 `sfz:rhodes`를 우선한다.

세 기타는 보통 코드로 쓴다. 한 번에 누르는 음은 저음부터 서로 다른 줄에 배치한 후 스트로크한다. 음역이 겹쳐 여섯 줄에 배치할 수 없으면 코드를 펼치거나 전위한다. 이 처리는 손의 전체 자세까지 검증하지는 않는다. 내부 줄 번호와 프렛은 WAV 합성에만 쓰며 MIDI에는 원래 음높이를 남긴다.

작은 셰이커는 `--part 'shaker drums sfz:handperc'`로 만들고 임시 음을 지운 뒤 `_shorts.shaker_bar(shaker, bar, pitch=70, velocity=60)`처럼 쓴다. 70, 72, 74 또는 55에서 시작하면 아래와 위 방향을 교대로 쓴다. 첫 믹스에서 타악기는 낮게 두었다. 봉고를 중심으로 쓸 때는 별도 트랙으로 분리해 볼륨을 올린다.

## 현악기와 선율 타악기

현악기는 각 섹션을 따로 녹음한 [VSCO 2 Community Edition](https://github.com/sgossner/VSCO-2-CE)에서 가져왔다. 선율 타악기는 [VCSL](https://github.com/sgossner/VCSL) 녹음을 사용한다. 두 발췌본 모두 CC0 1.0이다. 악기 샘플을 개별 파일로 Git에 올리지 않는다.

| 프리셋 | MIDI | 용도 |
|---|---|---|
| `sfz:violin`, `sfz:violin_pizz` | 55~86 | 바이올린 섹션의 지속음과 피치카토 |
| `sfz:viola`, `sfz:viola_pizz` | 48~86 | 비올라 섹션의 중간 성부와 짧은 응답 |
| `sfz:cello`, `sfz:cello_pizz` | 36~77 | 첼로 섹션의 저음과 현을 뜯는 반주 |
| `sfz:marimba` | 41~96 | 강약 세 단계의 마림바. 낮은 강약부터 시도한다. |
| `sfz:kalimba` | 51~97 | 탄자니아 칼림바. 녹음 전 여백과 각 음의 조율을 보정했다. |
| `sfz:glock` | 79~108 | 글로켄슈필. 고음이 쉬는 구간에서 짧게 사용한다. |
| `sfz:tine_box` | 76~97 | 칼림바의 첫소리와 글로켄슈필의 잔향으로 만든 오르골풍 합성 음색. 실제 오르골 녹음은 사용하지 않았다. |

현악기 기본 프리셋은 활로 켜는 실제 지속음에 맞춰 쓴다. 샘플에 무한 반복이나 음 사이를 잇는 전환 녹음이 없으므로 긴 음은 프레이즈마다 활을 다시 긋도록 나눈다. `_pizz` 프리셋은 두 테이크를 교대로 재생한다. 기본 공간 배치는 바이올린이 왼쪽, 비올라와 첼로가 오른쪽이다. 샘플마다 강약이 다르므로 악기를 바꾼 후 파트 레벨을 확인한다.

## 악기 선택

| ID | 용도와 연주 조건 | 파일 출처 |
|---|---|---|
| `sfz:osiris` | 피아노. MIDI 21~108. 페달은 CC64, 마이크 A/B/C는 CC100/101/102. 따로 쓰지 않으면 악보 화성에 맞춘 페달과 마이크 18/116/32를 쓴다. | [Osiris Piano](https://github.com/sfzinstruments/Osiris_Piano) |
| `sfz:emily` | 일렉트릭 기타. 4단계 강약과 반복 녹음, 손을 뗄 때 소리 포함. 세 음 이상 코드는 기본 스트로크 처리. | [Emilyguitar](https://github.com/sfzinstruments/karoryfer.emilyguitar) |
| `sfz:emily_clean` | 손 뗄 때의 뮤트 샘플을 뺀 기타. 빠른 반주나 말소리가 중심인 영상에 먼저 시도한다. | Emilyguitar |
| `sfz:meatbass` | 손가락으로 뜯는 더블베이스. CC106은 어택을 줄이며 기본값 22. 지나친 저음과 늘린 음을 피하려면 주로 MIDI 28~55 사용. | [Meatbass](https://github.com/sfzinstruments/karoryfer.meatbass) |
| `sfz:meatbass_arco` | 활로 켜는 더블베이스. 길게 받치는 저음에 사용한다. | Meatbass |
| `sfz:swirly` | 브러시 드럼. 킥 36, 스네어 38, 가장자리 40, 하이햇 42/44/46, 라이드 51. 46은 CC4로 열림 조절. 60/64는 쓸기, 62는 쓸기 멈춤. | [Swirly Drums](https://github.com/sfzinstruments/karoryfer.swirly-drums) |

기존 네 악기와 추가한 [Meta Open Sound](https://github.com/facebookincubator/Meta-open-sound)의 세 악기, [Gogodze Phu Vol II](https://github.com/sfzinstruments/karoryfer.gogodze-phu-vol-ii), [VCSL](https://github.com/sgossner/VCSL)의 사용 샘플은 해당 리비전에서 CC0 1.0이다. Meta의 별도 효과음 팩은 사용하지 않는다. [sfizz 1.2.3](https://github.com/sfztools/sfizz/releases/tag/1.2.3)은 BSD 2-Clause이며 원문을 `.runtime/sfizz-1.2.3/LICENSE`에 보관한다.

## 새 곡에서 사용하기

```powershell
$py = '.venv/Scripts/python.exe'
$studio = '.claude/skills/music-production/scripts/studio.py'
& $py $studio instruments sfz
& $py $studio start projects/new-cue --shorts --config music-config.json --title 'New Cue' --section a:4 --section b:4 --tempo 120 --part 'keys melody sfz:osiris' --part 'guitar rhythm sfz:emily_clean' --part 'bass bass sfz:meatbass' --part 'brushes drums sfz:swirly'
```

작성한 악보를 [기존 검토·출력 순서](SHORTS.md)대로 처리한다. 악기를 바꿀 때는 원본 스크립트의 해당 파트를 아래처럼 만들고 `_shorts.apply`의 `keep=None`으로 한 번 다시 연주한다.

```python
guitar = song.part('guitar', 'rhythm', engine='sfz', sfz='emily_clean')
bass = song.part('bass', 'bass', engine='sfz', sfz='meatbass',
                 performance={'cc': [[0, 106, 30]]})
vibes = song.part('vibes', 'melody', 'vcsl 0:11')
```

- 신호는 악기별로 다르다. CC1을 모든 악기의 강약으로 복사하지 않는다. SFZ 트랙은 음 세기, 길이, 연주 시점, 지정한 CC와 피치 벤드를 직접 사용한다. SoundFont 전용 `legato`, `round_robin`, `strings`, `key_map`, `dynamics` 설정을 옮기지 않는다.
- `composition.mid`는 악보와 연주 정보를 교환하는 용도다. 외부 MIDI 플레이어는 SFZ 음원을 함께 불러오지 않는다. 최종 음색은 WAV로 확인한다.
- 스타인웨이 B(`vcsl 0:0`)는 A#5와 B5의 강한 고역을 보정한 [원본 0.16.1](CHANGELOG.md)의 정식 뱅크 `vcsl-b15.sf2`를 쓴다. 재설치할 때는 `skills/music-production/scripts/fetch_soundbanks.py`의 `--only vcsl --tier full`을 사용한다. 쇼츠판에 포함된 설치 스크립트는 b14를 지정한다. 쇼츠판 `studio.py doctor --config music-config.json`에서 `SoundFont vcsl | build b15`를 확인한다.
- VCSL, VSCO 등 기존 음원도 계속 쓴다. 밝은 소리가 필요하면 기존 그랜드 피아노를, 부드러운 드럼이 필요하면 Swirly를 선택하는 식으로 섞는다. 개별 뱅크에 지정된 강약과 반복 녹음이 서로 다르다. 캐시 없이 새로 연주하면 같은 MIDI에서도 다른 테이크가 나올 수 있다.
- 지원하는 것은 등록된 프리셋이다. 임의 SFZ 경로는 악보에 넣을 수 없다. [sfizz API](https://github.com/sfztools/sfizz/blob/1.2.3/src/sfizz.h)를 별도 Python 프로세스에서 호출해 48kHz 스테레오 32비트 부동소수점으로 합성하고 기존 엔진으로 믹싱한다. 현재 Windows x64 전용이다.

## 음원 정리 기준

악기 확장은 중단했다. 설치된 음원 중 같은 역할의 SFZ를 먼저 고른다. 개선 이전의 폐기된 곡을 위해 악기를 다시 설치하지 않는다. 무손실 재인코딩은 중복과 미참조 파일을 정리한 후에도 공간이 부족할 때만 검토한다.

| 정리 대상 | 유지한 음원과 판단 근거 |
|---|---|
| `piano_osiris` | `sfz:osiris`가 같은 리비전의 녹음을 사용한다. |
| `iowa_guitar` | 녹음 자체는 다르지만 나일론 기타 역할과 음역은 `sfz:nylon`과 `sfz:finger`가 담당한다. |
| `bass_sneaky` | 피치카토는 `sfz:meatbass`로 연주한다. Sneaky의 별도 뮤트와 고스트 노트 프리셋은 제외했다. |
| `guitar_shiny` | 아치톱 전용 녹음 두 가지를 제외했다. 일렉 기타는 `sfz:emily`, 어쿠스틱 코드 반주는 `sfz:steel`을 쓴다. |
| Swirly, Meatbass | 등록된 브러시 키트와 두 더블베이스 프리셋이 참조하는 녹음을 모두 보존한다. 원본의 다른 프리셋을 쓰려면 ZIP에서 복구한다. |
| Meta Piano, VCSL | 재생에는 변환이 끝난 PCM 피아노를 쓰며, 원본 Opus는 ZIP에 보관한다. VCSL은 매핑에서 제외한 낮은 칼림바와 약한 타악기 녹음만 뺐다. |

한 SoundFont 안에 스피카토, 트레몰로, 독주, 다른 악기 등 별도로 필요한 소리가 있으면 파일 전체를 남긴다. 비교 스크립트는 기본 SoundFont의 Jazz Guitar와 Acoustic Bass를 기준으로 사용한다.

프로젝트 루트에서 `.venv/Scripts/python.exe -B sample_cleanup.py`는 변경 없이 점검한다. 이 스크립트는 등록된 모든 SFZ의 매핑과 포함 파일을 따라가며, 프로젝트에서 쓰는 SoundFont가 정리 대상이면 멈춘다. 새로 설치했을 때 정리하려면 목록을 확인하고 `--apply`를 붙인다. 삭제 전 원본 ZIP의 해시와 미참조 샘플의 내용을 확인한다. [매니페스트](.claude/skills/music-production/scripts/sfizz_banks.json)에 기록한 원본 및 정리본의 해시만 인정한다. 다른 파일 조합이나 새 매핑은 검토 없이 정리하지 않는다.

원래 SFZ 구성을 복원하려면 아래 지침으로 해당 ZIP의 누락된 파일만 원래 위치에 풀고 같은 명령으로 다시 확인한다. SoundFont가 꼭 필요한 이전 프로젝트를 복구할 때는 기존 설정을 입력으로 써서 필요한 이름만 지정한다. 예를 들어 `.venv/Scripts/python.exe -B .claude/skills/music-production/scripts/fetch_soundbanks.py --config music-config.json --runtime .runtime --only iowa_guitar --output local-config-restore.json`으로 별도 설정을 만든다. 복구한 곡에서는 그 설정을 사용한다.

## 유지보수와 확인

- 일렉트릭 피아노는 Jeff Learman의 [jRhodes3d](https://github.com/sfzinstruments/jlearman.jRhodes3d/tree/4508215a0ec6613a2af19d6f4dc7b329e0e7bba0)를 사용한다. [라이선스](https://github.com/sfzinstruments/jlearman.jRhodes3d/blob/4508215a0ec6613a2af19d6f4dc7b329e0e7bba0/LICENSE)에 따라 샘플은 CC BY 4.0, 매핑은 CC0이다. 복구할 때는 해당 리비전의 `LICENSE`, `jRhodes3d-mono.sfz`, `jRhodes3d-mono/` 폴더의 FLAC 65개만 `.runtime/sfz/jlearman.jRhodes3d-4508215a0ec6613a2af19d6f4dc7b329e0e7bba0/`에 경로와 바이트를 그대로 유지해 넣는다.

- 현악기와 선율 타악기는 새 설치에서만 `.venv/Scripts/python.exe -B fetch_chamber.py`로 발췌 ZIP을 받는다. 설치된 두 폴더가 이미 있으면 다운로드를 생략한다. `.venv/Scripts/python.exe -B prepare_chamber.py`로 SFZ 매핑을 만든다. 리비전과 SHA-256은 [sfizz_banks.json](.claude/skills/music-production/scripts/sfizz_banks.json)에 고정되어 있다.

- 새 악기는 이미 준비돼 있다. 복구할 때만 `.runtime/downloads`의 해당 ZIP을 `.runtime/sfz` 아래에 푼다. Meta는 `systems/instruments/`만, Gogodze는 WAV, SFZ, TXT와 LICENSE만, VCSL은 보관된 발췌본을 전부 사용한다. 각 ZIP의 최상위 폴더명은 유지한다. [prepare_acoustic.py](prepare_acoustic.py)를 프로젝트 Python으로 실행하면 기타의 줄별 매핑과 타악기 매핑을 만들고 업라이트의 Opus 음원을 FFmpeg로 PCM WAV로 변환한다. VCSL 발췌본은 해당 리비전의 원본 경로를 보존한 72개 WAV와 LICENSE로 구성했다.
- [acoustic_check.py](acoustic_check.py)는 새 출력 폴더를 인수로 받아 Paper Kite를 렌더링한다. SFZ 악기 이름과 건반은 `studio.py instruments sfz`에서 확인한다.

- [편성 비교 스크립트](sfz_compare.py)는 내부 회귀 검사에 사용한다. 사용자에게 악기 후보를 들려줄 때는 같은 음높이·세기·길이의 단음에 동일한 청취 음량을 적용해 반주 없이 비교한다.
- 쇼츠 제작 스킬을 갱신하면 악보와 연주 점검을 담당하는 `musiclib/shorts.py`와 믹스 청취 지점을 찾는 `musiclib/shorts_review.py`를 함께 보존한다.
- 원본 0.16에서 가져온 `musiclib/codekey.py`와 `musiclib/rawtake.py`도 함께 유지한다. 쇼츠판의 SFZ 파트는 `native_sfz.py`에서 검증한 음원과 전용 호스트로 렌더링한다.
- `.claude/skills/music-production/scripts/`의 `studio.py`, `sfizz_host.py`, [sfizz_banks.json](.claude/skills/music-production/scripts/sfizz_banks.json) 및 `musiclib/`의 `native_sfz.py`, `builder.py`, `model.py`, `perform.py`, `piano.py`, `render.py`, `shorts.py`, `starter.py`가 로컬 변경이다. 스킬 업데이트 시 함께 보존한다.
- `.runtime/downloads`에 보관한 원본 ZIP은 [매니페스트](.claude/skills/music-production/scripts/sfizz_banks.json)의 SHA-256으로 확인할 수 있다. 네 악기 ZIP의 최상위 폴더를 그대로 `.runtime/sfz/`에 풀고 sfizz의 `bin/Release/sfizz.dll`은 `.runtime/sfizz-1.2.3/` 아래에 둔다. 재생 전 뱅크와 DLL을 검사한다. 라이브러리를 바꿀 때는 새 파일의 출처, 매핑, 해시를 재검토한다.
- 테스트하려면 PowerShell에서 다음을 실행한다.

```powershell
$env:SHORTS_RENDER_TEST = '1'
.venv/Scripts/python.exe -B -m unittest -v test_sfz test_shorts
```
