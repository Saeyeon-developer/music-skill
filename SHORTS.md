# 쇼츠 BGM 제작 가이드

새 소편성 곡은 [SFZ 악기 선택과 비교](SFZ.md)를 먼저 참고한다. 아래 예시는 기존 SoundFont도 계속 사용하는 경우다.

어쿠스틱 편성은 `sfz:finger` 선율, `sfz:steel` 반주, `sfz:meta_piano` 업라이트 중에서 시작한다. 스틱 드럼은 `sfz:gogodze`, 셰이커는 `sfz:handperc`를 쓴다. 이때 `_shorts.shaker_bar(shaker, bar, pitch=70)`은 70과 71을 교대로 친다. [16초 예시](checks/paper-kite/full/loop.wav)

## 연주 차이 확인

[비교 MP3](checks/shorts-ab/A-B.mp3)는 같은 8마디를 A, 0.8초 간격, B 순서로 재생한다. [A](checks/shorts-ab/A.wav)와 [B](checks/shorts-ab/B.wav)는 각각 16초짜리 루프다.

- A는 기본 엔진의 연주 처리와 규칙적인 반주를 사용했다. 이전 7곡을 복원한 파일은 아니다.
- B는 같은 피아노, 마림바, 베이스, 셰이커, 카혼에 쇼츠 연주 프로필을 적용했다. 피아노의 가장 높은 음과 안쪽 음의 강약을 나누고, 반주 코드 4회와 셰이커 8회를 쉬었다. 4마디와 8마디 끝을 비교하기 좋다.
- 두 버전의 박자, 화성, 멜로디 음표, 샘플, 믹서 설정은 같다. 연주와 편곡을 함께 비교하는 예시다. 악기 샘플을 비교할 때는 B의 JSON을 복사해 한 파트의 음원만 교체하고 음량을 맞춘다.
- 다시 만들 때는 새 폴더로 출력한다. `.venv/Scripts/python.exe shorts_ab.py checks/ab-02`

## 다음 곡을 시작할 때

프로젝트 루트의 PowerShell에서 실행한다. 아래는 120 BPM, 4/4박자, 8마디 예시다. `studio.py start`는 파트별 임시 음 하나를 넣으므로 실제 음표와 화성은 생성된 `compose.py`에서 작성한다.

```powershell
$py = '.venv/Scripts/python.exe'
$studio = '.claude/skills/music-production/scripts/studio.py'
$cue = 'projects/first-cue'
& $py $studio start $cue --shorts --title 'First Cue' --tempo 120 --config music-config.json --section hook:4 --section reply:4 --part 'keys harmony vcsl 0:0' --part 'marimba melody vcsl 0:12' --part 'bass bass bass_finger 0:0' --part 'shaker drums vcsl_world 128:25'
```

`--shorts`는 엔진의 기본 연주 처리(version 2)에 추가로 작곡 단계의 표현을 적용한다. 옵션을 생략하면 기존 템플릿을 쓴다. 기존 WAV나 MIDI를 자동 변환하지 않는다.

### 연주와 편곡

- `_shorts.apply` 앞에 모든 음표를 쓴다. 같은 악보와 제목은 같은 연주를 만든다. 수정 전과 같은 프레이즈의 연주는 `keep`으로 유지한다. 프로필, 시드, 악기 등을 바꿀 때는 한 번 `keep=None`으로 실행한 뒤 원래대로 돌린다.
- 파트 ID의 첫 단어와 역할에 따라 프로필을 고른다. 자동으로 인식하기 어려운 이름에는 `profiles={'rhodes2': 'keys', 'pulse': 'grid'}`처럼 지정한다. 등록 가능한 값은 `keys`, `stabs`, `guitar`, `mallet`, `bass`, `kit`, `shaker`, `role`, `grid`다. `grid`는 추가 연주 표현만 생략한다. 엔진의 공통 템포, 페달, 기타 스트로크 등은 별도로 작동한다.
- `keys`와 `stabs`는 세기가 같은 코드에 음별 강약을 주고, 길이 비율을 직접 쓰지 않은 코드의 안쪽 음을 먼저 놓는다. 기타는 엔진의 악기별 스트로크를 살린다. 타악기의 녹음 테이크 교대는 기존 엔진과 해당 뱅크의 지원 범위를 따른다.
- 4분음표가 기준인 박자에서 셰이커를 쓸 때는 예시 키트의 임시 음을 아래 코드로 교체할 수 있다. `71`은 이 키트의 작은 셰이커다. 다른 키트에서는 키를 다시 확인한다. 시작 마디가 다르면 `phase=bar-시작마디+1`을 지정한다.

```python
for bar in range(1, 9):
    _shorts.shaker_bar(shaker, bar, pitch=71, velocity=72)
```

작곡 스크립트는 한 마디에 네 번 이상 치는 리듬이 8마디 이상 같은 위치에서 반복될 때 해당 마디를 출력한다. 강약이 일정한 파트와 모든 음을 똑같이 누르고 떼는 코드도 점검한다. 의도한 반복은 유지해도 된다. 반주에 빈자리가 필요하면 프레이즈 끝의 한 박자부터 비워 본다.

### 검토와 출력

```powershell
& $py "$cue/compose.py"
if ($LASTEXITCODE -ne 0) { throw '작곡 스크립트를 확인하세요.' }
& $py $studio validate "$cue/song.json"
if ($LASTEXITCODE -ne 0) { throw '악보 오류를 확인하세요.' }
& $py $studio round "$cue/song.json" --config music-config.json --output "$cue/r1"
```

검토와 수정을 마친 뒤 새 출력 폴더를 지정한다. `--light-without` 다음에는 실제로 뺄 파트 ID를 적는다.

```powershell
& $py shorts_mix.py "$cue/song.json" "$cue/delivery-01" --loop --light-without shaker
```

| 파일 | 용도 |
|---|---|
| `full/master.wav` | 원래 악보의 믹스와 잔향 포함 |
| `narration/master.wav` | 멜로디 6dB, 보조 멜로디 8dB, 악센트와 효과 4dB를 믹서에서 낮춤 |
| `light/master.wav` | 선택한 파트를 뺀 버전. `--light-without`을 쓸 때만 생성 |
| 각 폴더의 `loop.wav` | 마지막 잔향을 시작으로 돌린 루프. `--loop` 또는 악보의 루프 설정이 필요 |
| 각 폴더의 `composition.mid`, `effective.json`, `stems/` | 연주가 반영된 MIDI, 적용 내역, 악기별 오디오. `score.mid`는 세기가 80으로 통일된 악보용 |

내레이션 버전의 기본 목표는 -19 LUFS이며 원곡의 목표보다 크게 설정하지 않는다. `--bed-lufs -21` 등으로 조정한다. 실제 대사에 반응하는 자동 덕킹은 영상 편집 단계에서 적용한다. 악기 하나만 있는 곡은 마스터 음량을 맞추면서 파트 간 상대 음량 조절 효과가 사라진다.

루프는 마지막 화음과 첫 화음이 자연스럽게 이어지도록 작곡한 곡에 사용한다. 120 BPM, 4/4 기준 8마디는 16초, 15마디는 30초, 30마디는 60초다. 일반 마스터에는 잔향 시간이 추가되며 루프 설정은 엔진의 자동 템포 변화를 제한한다. 15초는 128 BPM에 8마디로 맞출 수 있다. 15초와 30초 버전은 마무리를 따로 편곡한다.

### 재검증

```powershell
$env:SHORTS_RENDER_TEST = '1'
& $py -B -m unittest -v test_shorts
```

스킬 폴더 교체 시 [SFZ 연동 파일 목록](SFZ.md)을 참고해 쇼츠 및 SFZ 변경을 보존하고 다시 검사한다.
