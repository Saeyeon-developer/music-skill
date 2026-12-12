# 쇼츠 BGM 제작 가이드

새 소편성 곡은 [SFZ 악기 선택과 비교](SFZ.md)를 먼저 참고한다. 아래 예시는 기존 SoundFont도 계속 사용하는 경우다.

어쿠스틱 편성은 `sfz:finger` 선율, `sfz:steel` 반주, `sfz:meta_piano` 업라이트 중에서 시작한다. 스틱 드럼은 `sfz:gogodze`, 셰이커는 `sfz:handperc`를 쓴다. 이때 `_shorts.shaker_bar(shaker, bar, pitch=70)`은 70과 71을 교대로 친다.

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

## 청취와 승인

수정이 끝나면 새 출력 폴더를 지정한다. 일반 곡은 아래처럼 실행한다. 처음과 끝이 이어지는 편곡이면 `--loop`를 붙인다. 악보에 루프가 있으면 그대로 적용한다.

```powershell
& $py shorts_mix.py "$cue/song.json" "$cue/delivery-01"
```

- 최상위 후보 WAV 한 개만 사용자가 듣도록 전달한다. 60초 루프는 48kHz 기준 2,880,000 프레임이다. 잔향을 포함하는 일반 곡은 실제 후보 길이를 확인한다.
- `full/`의 마스터와 스템, MIDI, 믹스 정보는 수정용이다. MP3, MP4, OGG, FLAC과 내레이션용 버전은 생성하지 않는다.
- `approval.json`에 파일명과 SHA-256, 길이, 승인 대기 상태를 보관한다. 수정 요청이 있으면 새 번호로 출력하고 해당 WAV를 다시 들려준다. 사용자가 특정 버전을 최종 승인했을 때만 그 폴더에 대해 아래 명령을 실행한다.

```powershell
& $py shorts_mix.py approve "$cue/delivery-01" --confirmed
```

승인된 WAV만 `bgm-collection/`으로 이동한다. 파일 내용이 변경됐거나 컬렉션에 같은 이름이 있으면 중단한다. 기술 검사 통과나 사용자의 단순 호평은 승인으로 취급하지 않는다.

### 재검증

```powershell
$env:SHORTS_RENDER_TEST = '1'
& $py -B -m unittest -v test_shorts
```

스킬 폴더 교체 시 [SFZ 연동 파일 목록](SFZ.md)을 참고해 쇼츠 및 SFZ 변경을 보존하고 다시 검사한다.
