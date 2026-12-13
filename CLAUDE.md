# music-studio

실제 악기 샘플로 BGM을 작곡하고 렌더링하는 폴더. 음악 요청에는 `music-production` 스킬을 쓴다.

- 스킬: `.claude/skills/music-production` (v0.13.0, https://github.com/owoevan-dev/music-skill 에서 복사)
- Python: `.venv/Scripts/python`
- 설정 파일: 프로젝트 루트의 `music-config.json` (이 작업 환경에는 이미 설치돼 있다)
- 새 쇼츠 BGM은 `AGENTS.md`와 `SHORTS.md`에 따라 `projects/<곡명>/`에 `studio.py start --shorts`로 시작한다. 템플릿에서 연주 표현을 적용하므로 `expression.apply`를 중복 호출하지 않는다. 최종 믹스는 `shorts_mix.py`로 WAV 한 개만 전달하고 사용자의 최종 승인 후에만 컬렉션으로 이동한다.
- 자연스러운 소편성은 `SFZ.md`의 피아노, 어쿠스틱 기타, 더블베이스, 스틱과 브러시 드럼, 손 타악기를 우선 검토한다. DAW 없이 프로젝트 내부의 sfizz로 재생된다.
- 악기 확장은 중단한다. 사용자가 다시 요청할 때까지 설치된 음원만 쓴다. 같은 역할의 악기는 SFZ를 우선하되 우쿨렐레는 기본 SoundFont의 Ukulele(`default 8:24`)를 쓴다. 복구할 때에도 [음원 정리 기준](SFZ.md)을 따르고 모든 SoundFont를 다시 설치하지 않는다. 무손실 변환은 마지막 수단으로 남긴다.
