# Windows: Antigravity 계정 분리 및 복구

Paseo Desktop 0.22.4, Windows x64, 내장 Antigravity 1.6.3, `paseo-agy-acp` 3.0.1 및 공식 두 번째 커널 1.5.29에서 경로 수정 후 검증했습니다. 새 Windows 시스템에서의 자동 설치는 제공하지 않습니다. macOS용 `install.py`와 zsh 자산을 그대로 실행하지 마세요.

## 핵심 경로 규칙

Windows에서 공식 CLI의 일반 `login`은 사용자 홈의 `.gemini`를 사용하고, ACP 어댑터는 `GEMINI_HOME`을 명시적인 `--gemini-dir` 인자로 넘길 수 있습니다. 이 둘이 다르면 일반 로그인 및 두 계정 비교는 성공해도 ACP의 `session/new`가 `Authentication required`로 실패할 수 있습니다.

두 프로필 각각에 대해 다음을 보장합니다.

- `HOME`과 `USERPROFILE`을 **같은 전용 디렉터리**로 지정합니다.
- `GEMINI_HOME`은 정확히 해당 `USERPROFILE\.gemini`입니다. agy1, agy2의 디렉터리는 서로 다르고, 접합점(junction)이나 심볼릭 링크로 공유하지 않습니다.
- `AGY_CLI_FORCE_FILE_TOKEN_STORAGE=true`를 로그인, ACP, 사용량 조회에 공통으로 전달합니다. 이 설정만으로 계정 분리가 증명되지는 않으므로 실제 계정 비교와 ACP 검증도 수행합니다.
- 로그인에 사용한 **같은 Windows 실행 파일**을 ACP와 사용량 조회에 사용합니다. 이미 1.5.29를 사용 중이면 공식 커널 경로와 어댑터 버전을 확인합니다. macOS 실행 파일이나 Homebrew 경로를 복사하지 않습니다.
- 토큰, 키체인, Credential Manager 자료를 열거나 다른 프로필/컴퓨터로 복사하지 않습니다.

## 수동 구성

1. 기존 Windows Paseo의 데몬 홈, 버전, 활성 에이전트 및 `config.json`을 확인합니다. 사용자 지정 프로바이더가 있으면 재사용하고, 중복 `agy 2`를 만들지 않습니다. 설정과 보조 스크립트는 변경 전에 백업합니다.
2. Windows용 공식 Antigravity CLI, Node.js, 기존에 사용하던 `paseo-agy-acp@3.0.1` 및 관리형 공식 커널을 설치합니다. 각 파일이 실제로 존재하고 `--version`이 예상 버전인지 확인합니다. Windows에서는 `.cmd`를 직접 ACP 실행 파일로 가정하지 말고 Node 실행 파일과 설치된 어댑터 JS 진입점의 **절대 경로**를 명령 배열에 넣습니다. CLI는 [Google 공식 설치 안내](https://antigravity.google/docs/getting-started/)를, 어댑터는 [기존 프로젝트](https://github.com/tiezbro/paseo-agy-acp)를 기준으로 합니다.
3. 예를 들어 `%USERPROFILE%\.paseo-agy-acp\agy1-home\.gemini`와 `%USERPROFILE%\.paseo-agy-acp\agy2-home\.gemini`를 준비합니다. 여기서 %USERPROFILE%은 원래 Windows 사용자 홈입니다. 다음 예시는 실제 경로로 치환하고 기존 JSON에 필요한 프로바이더만 병합합니다.

```json
{
  "agents": {
    "providers": {
      "antigravity": {
        "enabled": true,
        "command": ["C:\\path\\to\\agy.exe", "acp"],
        "env": {
          "HOME": "C:\\profiles\\agy1-home",
          "USERPROFILE": "C:\\profiles\\agy1-home",
          "GEMINI_HOME": "C:\\profiles\\agy1-home\\.gemini",
          "AGY_CLI_FORCE_FILE_TOKEN_STORAGE": "true",
          "AGY_CLI_DISABLE_AUTO_UPDATE": "true"
        }
      },
      "agy2-isolated": {
        "extends": "acp",
        "label": "agy 2",
        "enabled": true,
        "command": ["C:\\path\\to\\node.exe", "C:\\path\\to\\paseo-agy-acp\\dist\\ACP Connector\\main.js"],
        "env": {
          "HOME": "C:\\profiles\\agy2-home",
          "USERPROFILE": "C:\\profiles\\agy2-home",
          "GEMINI_HOME": "C:\\profiles\\agy2-home\\.gemini",
          "AGY_CLI_FORCE_FILE_TOKEN_STORAGE": "true",
          "AGY_CLI_DISABLE_AUTO_UPDATE": "true",
          "PASEO_AGY_ACP_OFFICIAL_BIN": "C:\\path\\to\\cli_windows_x64.exe"
        }
      }
    }
  }
}
```

4. 두 프로필에 대해 별도의 임시 터미널에서 설정의 환경 변수를 그대로 적용하고 해당 커널로 `login --status`를 실행합니다. 서명되지 않은 프로필만 사용자가 직접 로그인합니다. 계정 비교는 로그인 상태의 이메일을 로컬에서 비교하고 성공/실패만 표시합니다. 일반 로그인과 사용량 조회의 예:

```powershell
# 별도의 임시 PowerShell에서 실행. 실제 전용 홈/커널 경로로 치환합니다.
$profileHome = 'C:\profiles\agy2-home'
$kernel = 'C:\path\to\cli_windows_x64.exe'
$env:HOME = $profileHome
$env:USERPROFILE = $profileHome
$env:GEMINI_HOME = Join-Path $profileHome '.gemini'
$env:AGY_CLI_FORCE_FILE_TOKEN_STORAGE = 'true'
$env:AGY_CLI_DISABLE_AUTO_UPDATE = 'true'
Set-Location -LiteralPath $profileHome
& $kernel login --status
# 미로그인인 경우만: & $kernel login
& $kernel -p /usage --output-format json
```

5. Windows의 사용량 플러그인은 [기존 TypeScript 자산](assets/plugin/index.server.ts)의 zsh 보조 프로그램 호출만 Windows에 맞게 바꿉니다. 설정과 동일한 프로필 환경에서 동일한 커널을 실행하는 Node 보조 스크립트를 준비하고, `execCommand(nodeExe, [helper, "agy2", "status"])`, `execCommand(nodeExe, [helper, "agy2", "report"])`처럼 절대 경로로 실행합니다. 보조 스크립트의 `report`는 해당 커널의 `-p /usage --output-format json` 결과를 전달하며, 기존 `VERIFY`/`INELIGIBLE` 처리와 스키마를 유지합니다. 상태나 오류에 개인 이메일, 인증 링크/코드, 토큰을 출력하지 않습니다. `provider` 상수는 실제 설정의 두 번째 프로바이더 ID와 일치시킵니다.
6. 설정 저장 후 `paseo reload`를 실행합니다. 플러그인 변경에 재시작이 필요하다고 명시된 경우 실행 중인 에이전트가 없는지 확인하고 데몬만 재시작합니다. Desktop CLI가 PATH에 없으면 실제 설치 위치의 `resources\bin\paseo.cmd`를 사용합니다.

## 로그인은 성공하지만 ACP가 실패하는 경우

아래 확인을 **로그아웃이나 재로그인 전에** 실행합니다.

```powershell
.\scripts\check-windows-profile.ps1
# 다른 데몬 홈이나 프로바이더 ID를 사용하는 경우:
# .\scripts\check-windows-profile.ps1 -ConfigPath <config.json> -SecondaryProviderId <id>
```

스크립트는 설정의 경로 정합, 공유 경로 여부, 파일 인증 플래그와 토큰 **파일의 존재 여부**만 확인합니다. 파일 내용을 읽거나 수정하지 않으며, 토큰 파일이 없다는 사실만으로 미로그인이라 단정할 수 없습니다. 실제 오류 사례는 `agy2-home\.gemini\antigravity-cli`에 인증 파일이 있었지만 `GEMINI_HOME`이 별도의 `Antigravity 2` 폴더를 가리키는 상태였습니다.

복구 절차:

1. 두 로그인 상태와 계정이 다른지 확인합니다. 어댑터 `--doctor`의 `isolation.dataDir` 및 `oauthTokenPresent`와 일반 CLI가 사용하는 `USERPROFILE\.gemini\antigravity-cli`를 비교합니다.
2. 앞서 인증한 전용 `agy2-home\.gemini`가 올바른 경로임을 확인했다면, 토큰 이동이나 복사 대신 ACP 설정 및 보조 스크립트(로그인, 사용량, 재로그인)의 `GEMINI_HOME`을 해당 경로로 통일합니다. 다른 계정과 공유하거나 경로가 불명확하면 수정하지 말고 조사합니다.
3. 기존 설정을 보존하고 재로드한 후 아래 검증을 순서대로 실행합니다.

```powershell
paseo provider diagnostic antigravity
paseo provider diagnostic agy2-isolated  # 실제 ID로 변경
paseo plugin ls
paseo usage ls
# 실제 agy2-usage 보고서 ID:
paseo usage inspect <agy2-usage-report-id> --refresh
```

성공 조건은 두 프로필이 서로 다른 계정이고, 두 프로바이더의 ACP 진단이 Ready이며, 실제 agy2 Usage 보고서가 `available`인 것입니다. 파일 존재, CLI 로그인 성공 또는 플러그인 running만으로 완료 처리하지 않습니다. 위 버전 조합에서는 경로 정합 후 agy2 ACP `session/new` 성공(모델 8개), Usage 갱신 `available`(항목 4개)까지 확인했습니다. 모델의 실제 생성 요청, 다른 버전 및 신규 설치 전체는 별도 검증 대상입니다.
