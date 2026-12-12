# music-studio

현재 작업용 스킬은 `.claude/skills/music-production/`의 쇼츠용 확장판이다. `skills/music-production/`은 포크 원본이며, 원본을 업데이트하더라도 두 엔진을 덮어쓰거나 설정을 섞지 않는다. Git에는 코드와 문서만 추가한다. `.runtime/`, `.venv/`, 로컬 설정, `projects/`, `checks/`, `bgm-collection/`은 로컬에 보관한다.

음악 작업은 이 프로젝트의 `.claude/skills/music-production/SKILL.md`와 `SHORTS.md`를 참고한다. Python은 `.venv/Scripts/python.exe`, 설정은 루트의 `music-config.json`을 쓴다. 설치된 음원을 그대로 사용한다.

- 같은 역할의 악기는 SFZ를 우선한다. 기존 음원으로 대체할 수 없고 여러 곡에서 자주 쓸 필수 악기만 추가한다. 단발성 편곡을 위해 새 뱅크를 설치하지 않는다. 용량은 중복과 미사용 샘플부터 줄이고, 무손실 재인코딩도 마지막 수단으로 남긴다. [음원 정리 기준](SFZ.md)을 따른다.
- 새 곡의 일렉트릭 피아노는 `sfz:rhodes`를 우선한다. 우쿨렐레는 예외로 기본 SoundFont의 Ukulele(뱅크 8, 프로그램 24)를 사용한다.

- 새 쇼츠 BGM은 기본적으로 `projects/<곡명>/`에 `studio.py start --shorts`로 시작한다. 사용자가 지정한 길이, 용도와 스타일을 우선한다.
- 자연스러운 소편성 BGM은 `SFZ.md`에서 곡에 맞는 악기를 고른다. 어쿠스틱 기타는 `sfz:finger` 또는 `sfz:nylon`으로 선율을, `sfz:steel`로 코드 반주를 먼저 검토한다. 피아노는 `sfz:osiris` 또는 `sfz:meta_piano`, 일렉 기타는 `sfz:emily`, 더블베이스는 `sfz:meatbass`를 고려한다.
- 드럼은 브러시 `sfz:swirly` 또는 스틱 `sfz:gogodze`, 작은 셰이커는 `sfz:handperc`의 `_shorts.shaker_bar(shaker, bar, pitch=70)`을 우선 검토한다. 강한 타격음은 뒤로 두고 관악기는 요청이나 편곡상 필요가 있을 때만 사용한다. SFZ와 기존 SoundFont를 섞어도 된다.
- 현악기는 `sfz:violin`, `sfz:viola`, `sfz:cello`와 각 `_pizz` 버전을 쓴다. 가벼운 선율은 `sfz:marimba`, `sfz:kalimba`, `sfz:glock` 또는 오르골풍 조합 `sfz:tine_box`를 고려한다.
- 생성된 `compose.py`의 `_shorts.apply`가 연주 표현을 한 번 적용한다. `expression.apply`를 따로 추가하지 않는다. 파트별 프로필과 셰이커의 실제 키를 확인한다.
- 멜로디가 쉬는 자리와 4~8마디마다 바뀌는 반주 요소를 계획한다. 반복 경고를 검토하되 장르나 영상에 필요한 고정 박자는 유지한다. 내레이션이 있으면 말 사이에 멜로디가 응답하도록 쓴다.
- 원곡 검토와 수정 후 `shorts_mix.py`로 최종 믹스를 출력한다. 후보 WAV 한 개만 전달하며 실제 길이를 확인한다. 내레이션용 버전이나 다른 인코딩은 만들지 않는다.
- 사용자에게 해당 WAV의 최종 승인을 받은 뒤에만 `shorts_mix.py approve projects/<곡명>/<출력폴더> --confirmed`로 이동한다. 승인 전에는 `bgm-collection/`에 넣지 않는다.
- 작곡 스크립트, 악보 JSON, 연주 MIDI, 믹스 설정과 스템을 곡 폴더에 보존한다. 기존 `bgm-collection` 파일은 덮어쓰지 않는다.
