---
name: paseo-antigravity-usage
description: Set up separate Google Antigravity accounts and Usage reports in Paseo on macOS, or configure and diagnose their Windows isolation paths. Use for duplicate quotas, ACP authentication errors, or CLI version mismatches.
---

# Paseo에서 Antigravity 계정 두 개 사용하기

macOS의 Paseo 0.20.3과 `paseo-agy-acp` 3.0.1을 기준으로 합니다. Windows의 수동 구성 및 복구는 아래 Windows 절차를 따릅니다. 내장 Antigravity와 `agy 2`에 각각 전용 인증 폴더를 할당합니다. 두 계정 모두 로그인, ACP, 사용량 조회에서 `AGY_CLI_FORCE_FILE_TOKEN_STORAGE=true`를 사용합니다. 일반 터미널의 `agy` 로그인은 별도로 관리합니다.

## 운영체제 확인

- macOS: 아래 `install.py`와 zsh 보조 스크립트를 사용합니다.
- Windows: 기존 `install.py`나 zsh 스크립트를 실행하지 않습니다. Windows 전용 [수동 구성 및 복구 절차](windows.md)와 읽기 전용 `scripts/check-windows-profile.ps1`을 사용합니다. Windows에서는 `HOME`, `USERPROFILE`, `GEMINI_HOME`을 함께 맞춰야 합니다.

## macOS 설치 및 이전 버전 업데이트

1. PATH에서 `paseo`와 `paseo-agy-acp`를 찾을 수 있는지 확인합니다. 두 번째 계정에는 기존 어댑터용 실행 파일을 사용합니다. 기존 설치의 경로는 `~/.paseo/agy2-skill/kernel-path`에서 확인합니다.
2. 기본 계정에 사용할 macOS용 Antigravity **실행 파일** 1.5.30을 준비합니다. 디렉터리 이름과 실제 버전이 다를 수 있으므로 `--version`으로 확인합니다. Homebrew의 셸 래퍼를 지정하면 원본 경로가 바뀔 수 있습니다.
3. 스킬 디렉터리에서 아래 경로를 실제 위치에 맞춰 실행합니다. 어댑터용 실행 파일도 1.5.30이라면 `--primary-kernel`은 생략할 수 있습니다.

   ```sh
   python3 scripts/install.py \
     --kernel "$HOME/.local/opt/antigravity-cli-1.5.29/antigravity" \
     --primary-kernel "/path/to/antigravity-1.5.30"
   ```

설치기는 설정 변경 전에 `~/.paseo/config.json`을 백업하고 `paseo reload`를 실행합니다. 내장 프로바이더의 로그인, ACP, 사용량 조회는 모두 `~/.paseo/agy2-skill/bin/antigravity-1.5.30`을 사용합니다. 이 복사본에는 자동 업데이트를 끕니다. `agy 2`의 사용량은 로컬 플러그인이 수동 갱신 시 조회합니다.

이전 배포본에서 업데이트하면 기존 `agy2` 스크립트를 백업하고 두 번째 계정의 프로필을 재사용합니다. 사용자 지정 명령이나 환경 변수와 충돌하거나 다른 플러그인이 함께 활성화될 수 있으면 설치가 중단됩니다. 중단 사유를 확인하고 기존 설정을 보존합니다.

## macOS 로그인 및 확인

사용자가 직접 터미널에서 각 프로필의 `status`를 확인하고 미로그인 계정에만 `login`을 실행합니다. 기본 프로필을 처음 분리할 때는 원래 기본 Google 계정으로 새로 로그인합니다.

```sh
cd ~/.paseo/agy2-skill
./agy1 status
./agy2 status
./agy1 login  # 기본 Google 계정
./agy2 login  # 두 번째 Google 계정
./agy2 verify
```

`verify`는 두 전용 프로필의 로그인 이메일을 비교합니다. 인증 파일을 열거나 복사하지 않습니다. 두 계정이 다르면 아래 진단에서 두 프로바이더의 준비 상태를 확인합니다. Host → Usage에서 두 항목을 각각 갱신하고 `available` 상태인지 확인합니다.

```sh
paseo provider diagnostic antigravity
paseo provider diagnostic agy2-isolated
paseo usage
```

## 문제 해결

- **두 잔여량이 같을 때**는 `verify`로 계정부터 확인합니다. 기존 키체인을 사용하던 세션은 인증을 갱신할 수 있습니다. 새 설정으로 시작한 세션에서 확인합니다.
- **기본 사용량 조회 실패** 시 `./agy1 usage`와 `./bin/antigravity-1.5.30 --version`을 확인합니다. 1.5.30에서 로그인한 뒤 1.5.25로 조회했을 때 인증 오류가 발생했습니다. Paseo의 기본 명령과 로그인에 같은 실행 파일을 사용합니다.
- **Google 추가 확인**이 필요하면 사용자가 해당 프로필의 `usage` 명령으로 표시되는 링크를 직접 엽니다. 확인 후 사용량과 ACP 연결을 다시 검사합니다. 인증 링크와 코드는 공유하지 않습니다.
