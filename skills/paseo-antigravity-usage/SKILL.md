---
name: paseo-antigravity-usage
description: Configure or troubleshoot two separate Google Antigravity accounts in Paseo on macOS, including an ACP provider for the second account and separate quotas in Paseo Usage.
---

# Paseo에서 Antigravity 계정 두 개 사용하기

macOS의 Paseo 0.20.3, `paseo-agy-acp` 3.0.1, Antigravity CLI 1.5.29 조합에서 검증한 구성입니다. 내장 Antigravity와 기본 Google 로그인은 기존 방식으로 사용합니다.

1. `paseo`와 `paseo-agy-acp`를 PATH에서 찾을 수 있는지 확인합니다. Antigravity CLI 1.5.29의 실행 파일을 찾습니다. 관리형 커널의 기본 위치는 `~/.local/opt/antigravity-cli-1.5.29/antigravity`입니다.
2. 스킬 디렉터리에서 설치합니다.

   ```sh
   python3 scripts/install.py --kernel "$HOME/.local/opt/antigravity-cli-1.5.29/antigravity"
   ```

   설치기는 `~/.paseo/config.json`을 백업한 뒤 두 번째 ACP 프로바이더와 로컬 사용량 플러그인을 설정하고 Paseo 설정을 다시 읽습니다. 플러그인 전역 설정이 꺼져 있고 기존 등록 플러그인이 있으면, 그 플러그인도 활성화될 수 있으므로 설치를 멈춥니다.
3. 사용자가 직접 `~/.paseo/agy2-skill/agy2 login`을 실행하고 두 번째 Google 계정을 선택합니다. Google이 추가 확인을 요구하면 사용자가 직접 완료합니다. `~/.paseo/agy2-skill/agy2 usage`는 CLI의 Google 확인 안내를 터미널에 표시합니다. 인증 URL이나 코드를 공유할 필요는 없습니다.
4. `~/.paseo/agy2-skill/agy2 verify`로 두 계정이 다른지 확인합니다. `paseo provider diagnostic agy2-isolated`에서 `ACP session/new` 성공을 확인하고, Host → Usage에서 갱신한 뒤 기본 Antigravity와 `agy 2`가 별도 항목으로 표시되는지 확인합니다.

## 문제 해결

- Antigravity CLI 1.5.29에서 `GEMINI_HOME`이나 `SSH_CONNECTION`만 설정하면 macOS의 잠금 해제된 키체인을 공유할 수 있습니다. 이 구성은 로그인·사용량 조회·ACP에 `AGY_CLI_FORCE_FILE_TOKEN_STORAGE=true`를 사용합니다. CLI는 별도 홈의 `.gemini`를, ACP는 같은 디렉터리를 가리키는 `GEMINI_HOME`을 사용합니다.
- Paseo 0.20.3의 커스텀 ACP 프로바이더에는 자체 계정 사용량 조회가 없습니다. 로컬 플러그인이 `registerUsageSource`로 별도 항목을 등록하고 수동 갱신 시 공식 CLI에서 잔여량을 읽습니다.
- 설치가 기존 `agy 2` 구성을 감지하면 해당 구성의 프로바이더·사용량 상태부터 확인합니다. 이미 작동하는 구성을 추가 설치할 필요는 없습니다.
- 로그인 상태와 Antigravity 서비스 이용 자격은 별개입니다. 사용량과 ACP 모두 추가 인증 뒤 다시 확인합니다. 인증 파일의 내용이나 키체인 항목을 편집·복사할 필요는 없습니다.
