# 쇼츠 BGM 제작 가이드

새 소편성 곡은 [SFZ 악기 선택](SFZ.md)을 먼저 참고한다. 아래 예시는 로즈, 마림바, 더블베이스와 작은 셰이커를 사용한다.

## 작업 순서

1. 용도, 분위기, 대략적인 길이를 정한다. 영상에 계속 깔리는 음악이면 시작부터 쓸 수 있는 패턴을 만들고, 기승전결을 억지로 넣지 않는다.
2. 선율이 쉬는 자리와 4~8마디마다 바꿀 반주 요소를 정한다. 예를 들어 베이스의 끝음만 짧게 바꾸거나 마지막 박에 셰이커를 쉰다. 박자를 유지해야 하는 파트까지 모두 바꾸지 않는다.
3. 악보 상태에서 반복, 밀도와 음역을 점검한다. 음향 검토가 필요한 경우에만 초안을 렌더링한다.
4. 최종 믹스에서 강하게 튀는 타격음과 모노 재생을 점검하고, 후보 WAV 한 개에 대해 사용자의 승인을 기다린다.

30초, 60초 같은 길이는 연산량을 가늠하는 기준이다. 4/4박자에서 대략적인 마디 수는 `요청 초수 × BPM ÷ 240`이다. 예를 들어 120 BPM의 60초 곡은 30마디 전후로 계획하고 자연스러운 프레이즈 끝에서 마친다. 사용자가 후편집하므로 65초로 끝나도 된다. 정확한 길이를 별도로 요청하지 않았다면 자동 템포 변화와 잔향을 살리고, 초수를 맞추기 위한 재렌더링은 생략한다.

어쿠스틱 편성은 `sfz:finger` 선율, `sfz:steel` 반주, `sfz:meta_piano` 업라이트 중에서 시작한다. 스틱 드럼은 `sfz:gogodze`, 셰이커는 `sfz:handperc`를 쓴다. 이때 `_shorts.shaker_bar(shaker, bar, pitch=70)`은 70과 71을 교대로 친다.

## 다음 곡을 시작할 때

프로젝트 루트의 PowerShell에서 실행한다. 아래는 120 BPM, 4/4박자, 8마디 예시다. `studio.py start`는 파트별 임시 음 하나를 넣으므로 실제 음표와 화성은 생성된 `compose.py`에서 작성한다.

```powershell
$py = '.venv/Scripts/python.exe'
$studio = '.claude/skills/music-production/scripts/studio.py'
$cue = 'projects/first-cue'
& $py $studio start $cue --shorts --title 'First Cue' --tempo 120 --config music-config.json --section hook:4 --section reply:4 --part 'keys harmony sfz:rhodes' --part 'marimba melody sfz:marimba' --part 'bass bass sfz:meatbass' --part 'shaker drums sfz:handperc'
```

`--shorts`는 엔진의 기본 연주 처리(version 2)에 추가로 작곡 단계의 표현을 적용한다. 옵션을 생략하면 기존 템플릿을 쓴다. 기존 WAV나 MIDI를 자동 변환하지 않는다.

### 연주와 편곡

- `_shorts.apply` 앞에 모든 음표를 쓴다. 같은 악보와 제목은 같은 연주를 만든다. 수정 전과 같은 프레이즈의 연주는 `keep`으로 유지한다. 프로필, 시드, 악기 등을 바꿀 때는 한 번 `keep=None`으로 실행한 뒤 원래대로 돌린다.
- SFZ는 등록된 악기의 프로필을 쓰고 다른 파트는 ID의 첫 단어와 역할을 참고한다. 필요하면 `profiles={'rhodes2': 'keys', 'pulse': 'grid'}`처럼 지정한다. 등록 가능한 값은 `keys`, `stabs`, `guitar`, `mallet`, `bowed`, `pizz`, `bass`, `kit`, `shaker`, `role`, `grid`다. `grid`는 추가 연주 표현만 생략한다. 엔진의 공통 템포, 페달, 기타 스트로크 등은 별도로 작동한다.
- 건반, 기타, 선율 타악기, 베이스, 피치카토의 같은 단음이 같은 간격과 길이로 네 번 이상 이어지면 첫 박을 살리고 박 사이의 음을 낮춘다. 세기가 달라지거나 게이트, 타이밍, 아티큘레이션이 지정된 반복에는 이 강세를 추가하지 않는다. 완전히 고정하고 싶은 파트는 `grid`로 지정한다.
- `keys`와 `stabs`는 세기가 같은 코드에 음별 강약을 주고, 길이 비율을 직접 쓰지 않은 코드의 안쪽 음을 먼저 놓는다. 기타는 엔진의 악기별 스트로크를 살린다. 타악기의 녹음 테이크 교대는 기존 엔진과 해당 뱅크의 지원 범위를 따른다.
- 4분음표가 기준인 박자에서 예시의 셰이커 임시 음을 아래 코드로 교체한다. `sfz:handperc`는 70에서 시작해야 70과 71을 교대로 연주한다. 다른 키트에서는 키를 다시 확인한다. 시작 마디가 다르면 `phase=bar-시작마디+1`을 지정한다.

```python
for bar in range(1, 9):
    _shorts.shaker_bar(shaker, bar, pitch=70, velocity=60)
```

작곡 스크립트는 한 마디에 네 번 이상 치는 리듬이 8마디 이상 같은 위치에서 반복될 때 해당 마디를 출력한다. 강약이 일정한 파트와 모든 음을 똑같이 누르고 떼는 코드도 점검한다. 의도한 반복은 유지해도 된다. 반주에 빈자리가 필요하면 프레이즈 끝의 한 박자부터 비워 본다.

### 검토와 출력

```powershell
& $py "$cue/compose.py"
if ($LASTEXITCODE -ne 0) { throw '작곡 스크립트를 확인하세요.' }
& $py $studio validate "$cue/song.json"
if ($LASTEXITCODE -ne 0) { throw '악보 오류를 확인하세요.' }
& $py $studio review "$cue/song.json" --config music-config.json --output "$cue/review-01"
```

`review-01/arrangement.md`에서 파트별 밀도를 보고 `score_review.json`에서 음역과 충돌 지점을 확인한다. 선율이 4마디 이상 반 박도 쉬지 않으면 해당 마디가 출력된다. 영상의 배경을 너무 채울 때만 끝음을 줄이거나 한 박을 비운다. 이 과정은 오디오를 합성하지 않는다.

악보만으로 판단하기 어려울 때는 `& $py $studio round "$cue/song.json" --config music-config.json --output "$cue/r1"`으로 초안을 검토한다. 초안과 각 출력 버전은 곡 폴더의 `cache/`를 공유한다. 악기, 연주, 처리 조건이 바뀌지 않은 파트는 캐시 검증 후 재사용한다.

구간별 음표 밀도와 선율의 호흡을 비교하려면 `& $py $studio profile "$cue/song.json" --output "$cue/profile-01.json"`을 실행한다. 콘솔에는 구간별 요약이 나오고 파일에는 파트별 수치와 구간별 총 음표 수도 저장된다.

원본 0.16의 캐시 개선을 적용한 뒤 처음 렌더링하는 곡은 연주와 스템을 한 번 다시 만든다. 이후에는 파이썬 코드의 주석, 설명 문자열, 줄바꿈만 바뀌면 기존 결과를 재사용한다. SFZ 매핑과 샘플, DLL은 매번 파일 내용으로 검증한다.

## 청취와 승인

수정이 끝나면 새 출력 폴더를 지정한다. 일반 곡은 아래처럼 실행한다. 처음과 끝이 이어지는 편곡이면 `--loop`를 붙인다. 악보에 루프가 있으면 그대로 적용한다.

```powershell
& $py shorts_mix.py "$cue/song.json" "$cue/delivery-01"
```

- 최상위 후보 WAV 한 개만 사용자가 듣도록 전달한다. 실제 길이, LUFS, 트루피크와 편곡 경고는 해당 출력 폴더의 `review.json`에서 확인한다.
- `attacks`는 타악기, SFZ 선율 타악기와 악센트 파트의 개별 스템을 검사한다. 같은 키 조합이 5회 이상 등장할 때 첫 50ms 안의 피크가 중앙값보다 6dB 이상 높고 −40dBFS 이상인 지점을 최대 5개 표시한다. `strongest`는 파트에서 가장 큰 타격 후보이다. 전체 믹스에서 그 시점을 듣고, 한 음만 튀면 해당 음의 세기를, 파트 전체가 크면 파트 레벨을 먼저 조정한다.
- `mono.attention`은 최종 WAV를 0.4초씩 모노로 합쳤을 때 레벨이 약 6dB 이상 떨어지는 구간이다. 작은 소리는 제외한다. 해당 구간에서 선율이 사라지는지 확인하고 필요한 파트의 스테레오 폭과 위상을 점검한다. 이 경고들은 청취를 도우며 합격 여부나 음량을 자동으로 바꾸지 않는다.
- `full/`의 마스터와 스템, MIDI, 믹스 정보는 수정용이다. MP3, MP4, OGG, FLAC과 내레이션용 버전은 생성하지 않는다.
- `approval.json`에 파일명과 SHA-256, 길이, 승인 대기 상태를 보관한다. 수정 요청이 있으면 새 번호로 출력하고 해당 WAV를 다시 들려준다. 사용자가 특정 버전을 최종 승인했을 때만 그 폴더에 대해 아래 명령을 실행한다.

```powershell
& $py shorts_mix.py approve "$cue/delivery-01" --confirmed
```

승인된 WAV만 `bgm-collection/`으로 이동한다. 파일 내용이 변경됐거나 컬렉션에 같은 이름이 있으면 중단한다. 기술 검사 통과나 사용자의 단순 호평은 승인으로 취급하지 않는다.

### 재검증

```powershell
$env:SHORTS_RENDER_TEST = '1'
& $py -B -m unittest -v test_shorts test_sfz
```

스킬 폴더 교체 시 [SFZ 연동 파일 목록](SFZ.md)을 참고해 쇼츠 및 SFZ 변경을 보존하고 다시 검사한다.
