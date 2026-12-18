# Claude Safety Guard

Claude Code가 **실수로** 위험한 명령을 실행하거나 중요한 파일을 건드리는 것을 막는 `PreToolUse` Hook 플러그인입니다.
Python 표준 라이브러리만 사용하며, 평소에는 대화 컨텍스트에 아무것도 추가하지 않습니다(차단·확인 때만 이유 한 줄).

> 보안 경계가 아닙니다. 악의적인 우회나 프롬프트 인젝션 방어는 목표가 아닙니다. [알려진 한계](#알려진-한계)를 먼저 읽어 주세요.

## 동작

| 상황 | 판정 |
|---|---|
| 드라이브 루트·홈 폴더(와 그 상위) 재귀 삭제, `.git` 삭제 | 차단 |
| 디스크 포맷, `diskpart`, `Clear-Disk`, `mkfs` | 차단 |
| 비밀 파일(`.env*`, `.credentials.json`, `*.pem`, `id_rsa*`) 읽기 | 차단 |
| 비밀 파일 수정·삭제 | 확인 |
| `git push --force`, `git reset --hard`, `git clean -f`, 재귀 삭제, `find -delete` | 확인 |
| Claude 설정, `~/.claude/CLAUDE.md`, Hook, `.git/` 내부, 이 플러그인 파일 수정 | 확인 |
| 프로젝트 폴더 밖 파일 수정 (Edit/Write/NotebookEdit) | 확인 |

`.env.example`, `*.sample`, `*.template`은 허용합니다.

## 요구 사항

- Windows 10 이상 (개발·확인한 환경은 Windows 10)
- Claude Code **2.1.295 이상** (이전 버전은 `onFailure`를 지원하지 않아, Hook이 실패해도 작업이 진행됩니다)
- `python` 명령으로 실행되는 Python 3.9 이상 (확인한 버전은 3.14)

설치 전에 반드시 확인하세요.

```powershell
python --version
```

버전이 나오지 않으면(Microsoft Store 안내가 뜨는 경우 포함) 설치하지 마세요. Hook을 실행하지 못하면 **대상 도구가 모두 차단됩니다.**

## 설치

GitHub에서 설치:

```powershell
claude plugin marketplace add kysuniv-cyber/claude-safety-guard
claude plugin install safety-guard@claude-safety-guard
```

내려받은 폴더에서 설치:

```powershell
claude plugin marketplace add C:\path\to\claude-safety-guard
claude plugin install safety-guard@claude-safety-guard
```

설치 없이 한 세션만 시험:

```powershell
claude --plugin-dir C:\path\to\claude-safety-guard
```

Claude Code를 다시 시작한 뒤 `/hooks`에서 `PreToolUse` 항목을 확인합니다.

### 제거·복구

```powershell
claude plugin uninstall safety-guard@claude-safety-guard
```

Guard가 고장 나 도구가 모두 막히면 위 명령을 일반 터미널에서 실행하세요.

## 사용 예시

| Claude에게 한 요청 | 결과 |
|---|---|
| "`.env` 내용 보여줘" | `Safety Guard: 비밀 파일 읽기: .env` 차단 |
| "`.env.example` 보여줘" | 통과 |
| "강제 푸시해줘" (`git push --force`) | 확인 |
| "build 폴더 지워줘" (`rm -rf build`) | 확인 |
| "바탕화면에 메모 파일 만들어줘" (프로젝트 밖) | 확인 |

### 프로젝트별 규칙 추가

`<프로젝트>/.claude/safety-guard.json`에 규칙을 **더할 수만** 있습니다. 전역 규칙은 완화되지 않습니다.
예시는 [`examples/safety-guard.json`](examples/safety-guard.json)에 있습니다.

| 키 | 형식 |
|---|---|
| `secret_patterns` | 파일 이름 패턴 (`*.secret`) |
| `protected_patterns` | 전체 경로 패턴. 경로는 소문자와 `/`로 적습니다 (`*/data/*`) |
| `deny_command_patterns` | 명령 문자열 정규식 (차단) |
| `ask_command_patterns` | 명령 문자열 정규식 (확인) |

파일 형식이 잘못되면 도구가 차단되고 오류에 파일 경로가 표시됩니다. 편집기에서 직접 고치세요.

### 로그

차단·확인 판정만 `~/.claude/logs/safety-guard/YYYY-MM-DD.jsonl`에 기록합니다. 흔한 형태의 키·토큰·비밀번호는 `***`로 가리지만 완전하지 않으니, 로그를 공유하기 전에 확인하세요. 자동 삭제는 아직 없습니다.

## 구조

```
.claude-plugin/   plugin.json, marketplace.json
hooks/hooks.json  Hook 등록 (${CLAUDE_PLUGIN_ROOT} 사용)
scripts/          guard.py(진입점), rules.py(판정), common.py(경로·설정·로그), rules.json
tests/            unittest
examples/         프로젝트 설정 예시
```

```
도구 호출 → guard.py → rules.py 판정 → 차단 > 확인 > 통과 → 로그 + JSON 응답
```

- 명령은 `shlex`로 따옴표를 유지한 채 `;`, `&&`, `|`, 줄바꿈에서 나눠 각각 검사합니다.
- 단어가 아니라 명령 이름으로 판정해 `ruff format .`이나 `git commit -m "rm -rf /"`는 통과합니다.
- `bash -c`, `powershell -Command`, `cmd /c` 안의 명령도 검사합니다.
- 예외가 나면 exit 2로 끝내 차단합니다.

## 테스트

```powershell
python -X utf8 -B -m unittest discover -s tests
```

테스트는 명령을 문자열로만 판정하며 실제로 실행하지 않습니다.

## 알려진 한계

**놓칠 수 있는 것**
- 스크립트 파일, `python -c` 등을 통한 삭제, MCP 도구
- 홈에서 실행한 `rm -rf *`, 변수에 담긴 경로는 차단이 아니라 확인
- 폴더 전체 `Grep` 결과에 섞인 `.env` 내용, `git show HEAD:.env`
- 정션, 8.3 짧은 이름, `.env.`처럼 끝에 점을 붙인 이름

**오탐**
- heredoc 본문이나 주석에 적힌 `rm -rf /`
- 공개 파일인 `id_rsa.pub`, `cacert.pem`

**확인하지 않은 것**
- 대화형 화면의 확인창 동작, 특히 `auto`와 권한 우회 모드
- 실제 세션에서의 `PowerShell`, `Grep`, `Edit` 호출 (단위 테스트만 함)
- macOS, Linux

**미구현:** 변경 요약, 완료 알림, 코드 품질 검사, 로그 자동 정리

## 라이선스

[MIT](LICENSE)
