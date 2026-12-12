# DAW 없이 어쿠스틱 악기 사용하기

## 새 곡을 바로 시작할 때

[Paper Kite 16초 루프](checks/paper-kite/full/loop.wav)는 앞 8초에 손으로 뜯는 나일론 기타, 뒤 8초에 업라이트 피아노와 스틸 기타를 배치했다. [악보 작성 예시](acoustic_check.py)와 [악기별 WAV](checks/paper-kite/full/stems/)도 함께 확인할 수 있다.

| ID | 먼저 시도할 용도 | 연주 범위와 설정 |
|---|---|---|
| `sfz:finger` | 부드러운 선율, 분산화음 | 나일론 기타 손가락 연주. MIDI 40~83 |
| `sfz:nylon` | 강세에 따라 탄현이 바뀌는 선율 | MIDI 40~83. 손가락에서 약한 피크, 강한 피크로 넘어간다. |
| `sfz:steel` | 리듬 코드, 밝은 분산화음 | MIDI 40~84. 강약 구간 1~48, 49~96, 97~127 |
| `sfz:meta_piano` | 짧은 피아노 응답과 주선율 | 업라이트 MIDI 21~108. 4단계 강약 녹음을 섞으며 페달은 CC64 |
| `sfz:gogodze` | 작은 스틱 드럼 세트 | 킥 36, 스네어 계열 37/38/40, 탐 41/43/45, 하이햇 42/44/46. 46은 CC4로 개방 정도를 조절한다. 크래시와 라이드는 없다. |
| `sfz:handperc` | 잔잔한 리듬, 필인 | 탬버린 54와 55/56, 봉고 60/61과 뮤트 65/66, 콩가 계열 62~64, 카바사 69, 셰이커 70/71, 72/73, 74/75 |

세 기타는 보통 코드로 쓴다. 한 번에 누르는 음은 저음부터 서로 다른 줄에 배치한 후 스트로크한다. 음역이 겹쳐 여섯 줄에 배치할 수 없으면 코드를 펼치거나 전위한다. 이 처리는 손의 전체 자세까지 검증하지는 않는다. 내부 줄 번호와 프렛은 WAV 합성에만 쓰며 MIDI에는 원래 음높이를 남긴다.

작은 셰이커는 `--part 'shaker drums sfz:handperc'`로 만들고 임시 음을 지운 뒤 `_shorts.shaker_bar(shaker, bar, pitch=70, velocity=60)`처럼 쓴다. 70, 72, 74 또는 55에서 시작하면 아래와 위 방향을 교대로 쓴다. 첫 믹스에서 타악기는 낮게 두었다. 봉고를 중심으로 쓸 때는 별도 트랙으로 분리해 볼륨을 올린다.

## 먼저 들어 보기

[Window Seat 비교 MP3](checks/window-seat/A-B.mp3)에서 처음 16초는 기존 SoundFont, 16.8초부터는 SFZ다. [기존 WAV](checks/window-seat/A.wav)와 [SFZ WAV](checks/window-seat/B.wav)는 같은 지점부터 반복할 수 있다. [기존 개별 악기](checks/window-seat/A/stems/)와 [새 개별 악기](checks/window-seat/B/stems/)도 남겼다.

작곡 데이터의 음표 174개와 연주 MIDI의 시작, 종료, 음높이, 강약이 두 버전에서 일치한다. 두 버전 모두 피아노 페달 전환 8회, 기타 스트로크 19회가 적용됐다. 악기별 믹스 설정도 동일하다. 이 비교에는 음원과 재생 엔진 변화가 모두 포함된다. 새 피아노는 세 마이크 중 B를 중심으로 섞었다. 재생할 때는 기타의 손을 뗄 때 나는 소리, 베이스가 짧게 이어지는 곳, 피아노 음이 남는 길이와 브러시의 강세를 확인한다.

악기별 비교는 [피아노](checks/window-seat/instruments/keys.wav), [기타](checks/window-seat/instruments/guitar.wav), [더블베이스](checks/window-seat/instruments/bass.wav), [브러시 드럼](checks/window-seat/instruments/brushes.wav)에서 들을 수 있다. 각각 기존 8초, 무음 0.8초, 새 음원 8초 순서다. 같은 악기의 두 구간은 체감 음량을 맞췄으므로 실제 믹스에서 악기 간 음량 비율은 전체 비교로 확인한다.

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
- `composition.mid`는 악보와 연주 정보를 교환하는 용도다. 외부 MIDI 플레이어는 SFZ 음원을 함께 불러오지 않는다. 최종 음색은 WAV나 MP3로 확인한다.
- VCSL, VSCO 등 기존 음원도 계속 쓴다. 밝은 소리가 필요하면 기존 그랜드 피아노를, 부드러운 드럼이 필요하면 Swirly를 선택하는 식으로 섞는다. 개별 뱅크에 지정된 강약과 반복 녹음이 서로 다르다. 캐시 없이 새로 연주하면 같은 MIDI에서도 다른 테이크가 나올 수 있다.
- 지원하는 것은 등록된 프리셋이다. 임의 SFZ 경로는 악보에 넣을 수 없다. [sfizz API](https://github.com/sfztools/sfizz/blob/1.2.3/src/sfizz.h)를 별도 Python 프로세스에서 호출해 48kHz 스테레오 32비트 부동소수점으로 합성하고 기존 엔진으로 믹싱한다. 현재 Windows x64 전용이다.

## 유지보수와 확인

- 새 악기는 이미 준비돼 있다. 복구할 때만 `.runtime/downloads`의 해당 ZIP을 `.runtime/sfz` 아래에 푼다. Meta는 `systems/instruments/`만, Gogodze는 WAV, SFZ, TXT와 LICENSE만, VCSL은 보관된 발췌본을 전부 사용한다. 각 ZIP의 최상위 폴더명은 유지한다. [prepare_acoustic.py](prepare_acoustic.py)를 프로젝트 Python으로 실행하면 기타의 줄별 매핑과 타악기 매핑을 만들고 업라이트의 Opus 음원을 FFmpeg로 PCM WAV로 변환한다. VCSL 발췌본은 해당 리비전의 원본 경로를 보존한 72개 WAV와 LICENSE로 구성했다.
- [acoustic_check.py](acoustic_check.py)는 새 출력 폴더를 인수로 받아 Paper Kite를 렌더링한다. SFZ 악기 이름과 건반은 `studio.py instruments sfz`에서 확인한다.

- 프로젝트 루트의 [비교 스크립트](sfz_compare.py)는 `.venv/Scripts/python.exe -B sfz_compare.py checks/another-take`처럼 새 폴더에 출력한다.
- `.claude/skills/music-production/scripts/`의 `studio.py`, `sfizz_host.py`, [sfizz_banks.json](.claude/skills/music-production/scripts/sfizz_banks.json) 및 `musiclib/`의 `native_sfz.py`, `builder.py`, `model.py`, `perform.py`, `piano.py`, `render.py`, `shorts.py`, `starter.py`가 로컬 변경이다. 스킬 업데이트 시 함께 보존한다.
- `.runtime/downloads`에 보관한 원본 ZIP은 [매니페스트](.claude/skills/music-production/scripts/sfizz_banks.json)의 SHA-256으로 확인할 수 있다. 네 악기 ZIP의 최상위 폴더를 그대로 `.runtime/sfz/`에 풀고 sfizz의 `bin/Release/sfizz.dll`은 `.runtime/sfizz-1.2.3/` 아래에 둔다. 재생 전 뱅크와 DLL을 검사한다. 라이브러리를 바꿀 때는 새 파일의 출처, 매핑, 해시를 재검토한다.
- 테스트하려면 PowerShell에서 다음을 실행한다.

```powershell
$env:SHORTS_RENDER_TEST = '1'
.venv/Scripts/python.exe -B -m unittest -v test_sfz test_shorts
```
