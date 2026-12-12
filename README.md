# ClipForge AI

AI 기반 숏폼 영상 스크립트 및 자동 편집 도구

## 프로젝트 소개
ClipForge AI는 사용자가 영상 주제를 입력하면 AI가 숏폼용 스크립트를 자동 생성하고, 자막·컷 편집·재생 장면 구성까지 함께 추천해주는 웹 서비스입니다. 개인 크리에이터, 마케터, 교육 콘텐츠 제작자들이 빠르게 고품질의 숏폼 영상을 제작할 수 있도록 돕는 것을 목표로 합니다.

## 배경 및 문제 정의
숏폼 콘텐츠는 조회수와 도달률이 높지만, 제작 과정은 매우 번거롭습니다. 대부분의 사용자는 다음 단계를 모두 수동으로 처리해야 합니다.

- 아이디어를 떠올리는 단계
- 스크립트 작성
- 자막 생성
- 영상 편집
- 업로드용 문구와 해시태그 구성

특히 개인 크리에이터나 소상공인은 제작 시간을 줄이기 어렵고, 영상 퀄리티를 유지하기에도 많은 노력이 필요합니다. 이 프로젝트는 AI를 활용해 콘텐츠 제작을 자동화하고, 누구나 빠르게 숏폼 영상을 제작할 수 있도록 지원합니다.

## 핵심 기능

### 1. AI 스크립트 자동 생성
- 사용자 입력 기반 숏폼 스크립트 생성
- 주제, 타깃, 톤(유머/설명형/전문형)을 반영한 문장 구성
- Hook 문구, 핵심 메시지, CTA 자동 생성

### 2. 자동 편집 및 자막 생성
- 스크립트에 맞춘 컷 분할 및 편집 시나리오 생성
- 자막 자동 삽입
- 영상 길이와 타이밍 최적화
- B-roll 이미지/영상 추천 기능

### 3. 업로드 최적화 및 분석 추천
- 제목, 설명, 해시태그 자동 생성
- 업로드 전 시청자 반응을 고려한 콘텐츠 점검
- 주제별 최적 포맷 추천

## 주요 목표
- 숏폼 영상 제작 시간을 단축한다.
- 비기술자도 손쉽게 고품질 콘텐츠를 생성할 수 있게 한다.
- 콘텐츠 제작의 반복 작업을 자동화한다.
- 소규모 창작자와 교육/마케팅 분야에서 실사용성을 높인다.

## 기술 스택

### Frontend
- React
- Next.js
- TypeScript

### Backend
- Python (FastAPI)
- Node.js (Optional)
- REST API 기반 서비스 구조

### AI / ML
- OpenAI API 또는 기타 LLM API
- Whisper 기반 음성 인식
- TTS / 음성 변환 기술
- 텍스트 기반 콘텐츠 추천 모델

### Media Processing
- FFmpeg
- OpenCV

### Database
- PostgreSQL
- SQLite (개발 환경)

### Storage / Infra
- AWS S3
- Vercel
- Render / Railway / AWS EC2

### 협업 및 DevOps
- GitHub
- GitHub Actions
- Docker

## Backend API (FastAPI)

프로젝트 생성·조회·삭제와 템플릿 기반 스크립트 초안 생성을 제공하는 MVP 백엔드입니다. 초안 생성은 외부 AI API에 연결되지 않은 로컬 템플릿 방식이며, 결과를 게시 전에 검토해야 합니다. 프로젝트 데이터는 기본적으로 SQLite의 `data/clipforge.db`에 저장됩니다.

### 로컬 실행

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m uvicorn backend.app.main:app --reload
```

API 문서는 `http://localhost:8000/docs`, 상태 확인은 `http://localhost:8000/health`에서 볼 수 있습니다.
Swagger UI 정적 파일은 백엔드가 로컬에서 제공하므로 문서 화면을 여는 데 외부 CDN 접속이 필요하지 않습니다.

- `POST /api/projects`: `topic`, `target`, `tone`(`humor`, `explanatory`, `professional`)으로 프로젝트 생성
- `GET /api/projects` 및 `GET /api/projects/{id}`: 프로젝트 조회
- `POST /api/projects/{id}/generate`: 스크립트와 장면·자막·게시 문구 초안 생성
- `DELETE /api/projects/{id}`: 프로젝트 삭제

`DATABASE_PATH` 환경 변수로 SQLite 파일 위치를 바꿀 수 있습니다.

### Docker 실행

```powershell
docker compose up --build
```

컨테이너는 8000번 포트에서 API를 제공하고 SQLite 데이터는 Compose 볼륨에 보존합니다.

테스트와 린트는 `python -m pip install -r requirements-dev.txt` 후 `python -m coverage run --source=backend.app -m unittest discover -s tests -v`, `python -m coverage report --fail-under=80`, `ruff check .`로 실행합니다. CI도 backend 전체 커버리지가 80% 미만이면 실패합니다.

## 패키지·컨테이너 배포와 보안 자동화

- npm API 클라이언트는 [`packages/clipforge-api-client`](packages/clipforge-api-client/README.md)에 있으며, 현재 버전은 `1.0.1`입니다.
- npm 패키지는 `main`에 병합된 뒤 `npm-v1.0.1` 형식의 태그를 푸시하거나 `Publish npm package` 워크플로를 `main`에서 수동 실행하면 GitHub Packages에 게시됩니다.
- Docker 워크플로는 PR에서 이미지를 빌드하고 API를 검증하며, `main` 푸시 또는 `v*` 태그에서 검증에 성공하면 `ghcr.io/wdh0417/oss2026-backend`로 푸시합니다.
- Dependabot은 매주 월요일(KST) Python, npm, GitHub Actions 업데이트를 관리하고 patch/minor 업데이트를 그룹화합니다. CI가 통과한 patch/minor 업데이트만 자동 병합 대상으로 하고 major 업데이트는 자동 병합하지 않습니다. GitHub 저장소에서 `main`의 필수 상태 검사를 브랜치 보호 규칙에 지정해야 자동 병합이 해당 검사를 기다립니다.
- `Dependency security report`는 `npm audit`을 실행하고 GitHub Actions 요약 및 artifact로 결과를 남깁니다. Snyk 검사도 활성화하려면 저장소 Actions secret에 `SNYK_TOKEN`을 설정하세요. 취약점 발견이나 스캐너 오류는 워크플로 실패로 표시됩니다.

## 프런트엔드 및 GCP 배포

`frontend/`는 FastAPI에 연결되는 정적 ClipForge UI입니다. `Deploy ClipForge` 워크플로는 `main`에 푸시되면 백엔드 이미지를 Artifact Registry에 빌드·푸시하고 Cloud Run에 배포한 뒤 `/health`와 프로젝트·스크립트 생성 API를 확인합니다. 같은 워크플로가 GitHub Pages 프로덕션 사이트도 배포합니다.

### GitHub Pages 및 PR 미리보기

1. 저장소 **Settings → Pages → Build and deployment → Source**를 `GitHub Actions`로 설정합니다.
2. `main`에 병합된 배포는 Pages 프로덕션 사이트를 갱신합니다.
3. 저장소 내부 PR에는 `https://wdh0417.github.io/oss2026/pr-preview/pr-<번호>/` 미리보기가 게시되고, PR 댓글에 링크가 추가됩니다. PR을 닫으면 미리보기 파일이 정리됩니다.
4. 포크 PR은 Pages 쓰기 권한을 부여하지 않으므로 미리보기를 배포하지 않습니다. PR 미리보기는 배포된 프로덕션 백엔드 URL을 사용하며, 첫 프로덕션 배포 전에는 백엔드 연결이 없을 수 있습니다.

로컬에서 UI를 실행하려면 백엔드를 먼저 실행한 후 별도 터미널에서 다음 명령을 사용합니다.

```powershell
python tools/build_frontend.py --api-url http://localhost:8000 --output dist
python -m http.server 8080 --directory dist
```

브라우저에서 `http://localhost:8080`을 엽니다. 로컬 백엔드는 기본적으로 이 origin을 허용하고, Cloud Run 배포는 GitHub Pages origin을 허용하도록 설정합니다. 다른 origin을 사용할 때는 백엔드의 `CORS_ORIGINS` 환경 변수에 쉼표로 구분해 지정하세요.

### Cloud Run 자동 배포 설정

Google Cloud에서 다음을 한 번 설정합니다.

1. `run.googleapis.com`, `artifactregistry.googleapis.com`, `iamcredentials.googleapis.com`, `monitoring.googleapis.com` API를 활성화합니다.
2. Artifact Registry에 Docker 형식의 `clipforge` 저장소를 만들고 Cloud Run과 같은 region에 둡니다. 예: `gcloud artifacts repositories create clipforge --repository-format=docker --location=asia-northeast3 --project=YOUR_GCP_PROJECT_ID`.
3. GitHub Actions OIDC용 Workload Identity Federation provider와 서비스 계정을 구성합니다. 서비스 계정에는 Cloud Run 배포 권한, Artifact Registry writer, 배포 서비스 계정에 대한 `iam.serviceAccountUser` 권한을 부여하고, WIF principal은 이 저장소로 제한합니다. 서비스 계정 키는 만들거나 저장하지 않습니다.
4. GitHub 저장소 **Settings → Secrets and variables → Actions → Variables**에 다음 변수를 추가합니다.
   - `GCP_PROJECT_ID`: GCP 프로젝트 ID
   - `GCP_REGION`: 예: `asia-northeast3`
   - `GCP_WORKLOAD_IDENTITY_PROVIDER`: `projects/.../locations/global/workloadIdentityPools/.../providers/...` 형식의 provider 리소스 이름
   - `GCP_SERVICE_ACCOUNT`: 배포에 사용하는 서비스 계정 이메일
5. `main`에 푸시하거나 Actions에서 `Deploy ClipForge`를 `main` 브랜치로 수동 실행합니다.

배포는 Cloud Run startup/liveness probe를 `/health`에 연결하고 배포 후 실제 프로젝트 및 스크립트 API 호출을 검증합니다. Cloud Run은 요청 지표를 Cloud Monitoring에, 애플리케이션 로그를 Cloud Logging에 자동으로 보냅니다. 추가 가용성 점검과 5xx 알림 정책은 첫 Cloud Run 배포 후 다음과 같이 생성할 수 있습니다.

```powershell
gcloud auth application-default login
$projectId = "YOUR_GCP_PROJECT_ID"
$serviceUrl = gcloud run services describe clipforge-backend --project $projectId --region asia-northeast3 --format="value(status.url)"
$cloudRunHost = ([uri]$serviceUrl).Host
Set-Location infra\gcp\monitoring
terraform init
terraform apply "-var=project_id=$projectId" "-var=cloud_run_host=$cloudRunHost"
```

Terraform은 `/health`를 매분 확인하는 Cloud Monitoring uptime check와 3분 연속 가용성 저하 또는 5xx 응답에 대한 alert policy를 설정합니다. 알림을 이메일 등으로 전달하려면 `notification_channels` 변수에 Cloud Monitoring 알림 채널 리소스 이름을 전달하세요. 로그와 지표는 GCP Console의 **Cloud Run → 서비스 → Logs/Metrics** 및 **Monitoring → Alerting**에서 확인할 수 있습니다.

**데이터 보존 주의:** 기본 백엔드 저장소는 SQLite입니다. Cloud Run 인스턴스의 파일시스템은 영구 저장소가 아니며 인스턴스 간 공유되지 않으므로 SQLite 설정의 배포는 데모·검증용입니다. `DATABASE_URL`에 Cloud SQL for PostgreSQL 연결을 설정하면 프로젝트와 분석 이벤트를 영속 저장할 수 있습니다. SQLite에서 PostgreSQL로 기존 데이터를 자동 이전하지 않으므로 전환 전에 필요한 데이터는 별도로 이전하세요.

2주 A/B 테스트를 Cloud Run에서 운영하려면 Cloud SQL Admin API를 활성화하고, Cloud SQL 인스턴스와 `clipforge` 데이터베이스를 먼저 준비하세요. Cloud Run runtime 서비스 계정에 `Cloud SQL Client` 및 `Secret Manager Secret Accessor` 권한을 부여합니다. GitHub Actions Variables에 `CLOUD_SQL_INSTANCE`(예: `project:asia-northeast3:instance`), `DATABASE_URL_SECRET`(Secret Manager secret ID), `CLOUD_RUN_SERVICE_ACCOUNT`(권한을 부여한 runtime 서비스 계정 이메일)을 모두 설정하고, 해당 Secret에 다음 형식의 PostgreSQL URL을 저장합니다. 비밀번호는 URL 인코딩해야 합니다.

```text
postgresql://clipforge:URL_ENCODED_PASSWORD@/clipforge?host=/cloudsql/PROJECT_ID:REGION:INSTANCE
```

`Deploy ClipForge`는 세 변수가 모두 설정되면 Cloud SQL 연결과 Secret의 `DATABASE_URL`을 Cloud Run에 연결하며, 일부만 설정되면 배포를 실패시킵니다. 설정되지 않으면 SQLite로 배포되므로 A/B 2주 운영을 시작하지 마세요. SQLite 모드는 로컬 개발·테스트용입니다.

## Feature Flags 및 A/B 테스트

실험 가설, 실행 절차, 결과 기록은 [EXPERIMENT_RECORD.md](./EXPERIMENT_RECORD.md)에 관리합니다.

백엔드는 `GET /api/client-config`에서 feature flag와 실험 variant를 반환합니다. 브라우저는 `localStorage`의 `clipforge_anonymous_user_id`에 UUID를 보관해 방문 간 동일한 익명 사용자를 식별합니다. 사용자 ID는 페이지 하단의 실험 ID에 표시되며 요청의 `X-ClipForge-User-ID` 헤더로 전달됩니다.

현재 flag는 `project_history`, `script_copy`, `professional_tone` 세 가지이며 모두 기본 활성화되어 기존 UI 동작을 유지합니다. 각 flag는 다음 환경 변수로 제어합니다.

- `CLIPFORGE_FEATURE_<NAME>_ENABLED`: 전역 활성화 여부 (`true`/`false`)
- `CLIPFORGE_FEATURE_<NAME>_TARGET_USERS`: 전역 비활성화 시에도 활성화할 UUID 목록(쉼표 구분)
- `CLIPFORGE_FEATURE_<NAME>_EXCLUDED_USERS`: 전역 활성화 상태와 관계없이 비활성화할 UUID 목록

예를 들어 `CLIPFORGE_FEATURE_SCRIPT_COPY_ENABLED=false`와 `CLIPFORGE_FEATURE_SCRIPT_COPY_TARGET_USERS=<UUID>`를 지정하면 해당 사용자에게만 복사 기능이 활성화됩니다. 제외 목록은 대상 목록보다 우선합니다. 잘못된 bool 값이나 UUID는 기본값으로 묵살하지 않고 API 오류로 드러납니다.

`script_result_layout` 실험은 `classic`(A)과 `scene_first`(B) 두 variant를 사용자 UUID·실험 이름·salt의 SHA-256 해시로 결정하므로 동일 사용자는 재방문·서버 재시작 후에도 같은 variant를 받습니다. `CLIPFORGE_EXPERIMENT_SCRIPT_RESULT_LAYOUT_ENABLED=false`로 끄면 모두 `classic`을 받습니다. 진행 중인 실험의 salt를 바꾸면 배정이 달라지므로, 새 실험 버전으로 분리할 때만 `CLIPFORGE_EXPERIMENT_SCRIPT_RESULT_LAYOUT_SALT`를 변경하세요.

브라우저는 variant에 대해 `exposure` 이벤트를 한 번 기록하고, 스크립트 생성 성공 시 `conversion` 이벤트를 기록합니다. `POST /api/analytics/events`는 이벤트 ID 중복 제출을 멱등 처리하고 현재 사용자에게 배정된 variant와 맞지 않는 이벤트는 거부합니다. 이벤트는 `analytics_events` 테이블에 익명 UUID, 실험/variant, 이벤트 종류, 시각만 저장하며 프로젝트 내용은 저장하지 않습니다. 기본 저장소는 로컬 SQLite이며 `DATABASE_URL`을 지정하면 PostgreSQL을 사용합니다.

### LLM 페르소나 평가 및 2주 A/B 운영

10개의 서로 다른 LLM 가상 페르소나가 각자 시나리오를 수행해 스크립트를 생성하고 평가하는 도구가 있습니다. 백엔드를 실행한 뒤 PowerShell에서 OpenAI 키를 환경 변수로 설정하고 실행합니다. 키를 저장소에 커밋하지 마세요. 기본 모델은 `gpt-4o-mini`이며 `OPENAI_MODEL` 또는 `--model`로 변경할 수 있습니다.

```powershell
$env:OPENAI_API_KEY = "<YOUR_OPENAI_API_KEY>"
python -m tools.evaluate_personas --backend-url http://localhost:8000
```

결과는 `reports/persona-feedback-<UTC timestamp>.json`에 생성됩니다. 결과에는 persona별 시나리오, 배정 variant, 생성 스크립트, 평점·이유가 들어갑니다. 이는 LLM이 만든 **합성 피드백**이며 실제 사용자 10명의 의견으로 보고하면 안 됩니다. 합성 페르소나는 임시 프로젝트를 만들고 평가 후 삭제하며, 운영 A/B의 exposure/conversion 이벤트를 기록하지 않습니다. 실행당 페르소나별 OpenAI 평가 요청이 발생할 수 있습니다.

실제 2주 운영에서는 실험 salt와 variant 설정을 고정하고, 실제 브라우저의 익명 사용자가 생성한 exposure 및 conversion 이벤트만 측정합니다. 실험 시작일·종료일을 UTC 기준으로 기록한 뒤 다음과 같이 고유 노출 사용자 기준 보고서를 생성합니다.

```powershell
python -m tools.report_ab_test --start-date YYYY-MM-DD --end-date YYYY-MM-DD --output reports/ab-test.json
```

보고서는 각 variant의 고유 노출 사용자 수, 고유 전환 사용자 수, 전환율, `scene_first`의 classic 대비 절대·상대 차이를 제공합니다. 비율은 0~1 값으로, `absolute_lift=0.05`는 전환율 5%p 상승을 뜻합니다. 결과는 기술통계이며 통계적 유의성을 주장하지 않습니다. 14일 미만 기간은 보고서에서 2주 미완료로 표시됩니다. 테스트 데이터는 `DATABASE_URL`로 지정한 PostgreSQL에 저장되며, SQLite 경로도 로컬 개발에서는 사용할 수 있습니다.

이 사용자 ID는 로그인 계정이 아니라 브라우저가 만든 익명 식별자이며 클라이언트에서 변경할 수 있습니다. 따라서 feature flag는 UI rollout/실험 용도이고 인증·인가 또는 보안 제어에 사용하면 안 됩니다.

로컬 실행에서는 백엔드를 시작하기 전에 PowerShell에서 `$env:CLIPFORGE_FEATURE_SCRIPT_COPY_ENABLED = "false"`처럼 설정할 수 있습니다. 특정 사용자만 허용하려면 페이지 하단의 실험 ID를 복사해 `CLIPFORGE_FEATURE_SCRIPT_COPY_TARGET_USERS`에 지정하세요. Cloud Run은 `gcloud run services update clipforge-backend --project $projectId --region $region --update-env-vars "CLIPFORGE_FEATURE_SCRIPT_COPY_ENABLED=false,CLIPFORGE_FEATURE_SCRIPT_COPY_TARGET_USERS=$targetUserId"`처럼 변경할 수 있습니다. 배포 워크플로도 `--update-env-vars`를 사용해 별도로 설정한 flag 환경 변수를 보존합니다.

## 시스템 구성

### 사용자 흐름
1. 사용자가 영상 주제와 타깃 입력
2. AI가 스크립트 생성
3. 자동 편집 시나리오 생성
4. 자막 및 컷 구성
5. 업로드용 제목, 설명, 해시태그 생성
6. 결과물 다운로드/업로드

### 구성 요소
- Web Frontend: 사용자 입력 및 결과물 관리
- AI Engine: 스크립트 생성 및 콘텐츠 최적화
- Video Processing Module: 자막/컷 편집 자동화
- Database: 사용자 데이터 및 프로젝트 저장
- Storage: 영상/이미지/결과물 저장

## 16주 프로젝트 마일스톤

### 1~2주: 기획 및 문제 정의
- 사용자 요구 분석
- 경쟁 서비스 조사
- MVP 범위 선정
- 기능 명세서 작성

### 3~4주: 설계 및 데이터 모델링
- UI/UX 와이어프레임 작성
- DB 스키마 설계
- API 설계
- 프로젝트 구조 설정

### 5~6주: 기본 프레임워크 구현
- 프론트엔드 기본 화면 구성
- 사용자 인증 기능 구현
- 백엔드 API 서버 구성
- 프로젝트 생성 및 관리 기능 구현

### 7~8주: AI 스크립트 생성 기능 구현
- LLM 기반 스크립트 생성 API 연동
- 주제별 스크립트 생성 로직 개발
- 사용자 입력값 기반 결과물 출력

### 9~10주: 자동 편집 및 자막 기능 구현
- 컷 구성 로직 개발
- 자막 생성 기능 구현
- FFmpeg 기반 영상 편집 파이프라인 구성

### 11~12주: 업로드 최적화 기능 구현
- 제목/설명/해시태그 생성
- 생성 결과물 품질 점검
- 사용자 피드백 반영

### 13~14주: 통합 테스트 및 개선
- 기능 통합 테스트
- 성능 최적화
- UI/UX 개선
- 버그 수정 및 안정화

### 15~16주: 배포 및 발표 준비
- 서비스 배포
- README 및 발표 자료 작성
- 시연 준비
- 최종 평가 및 결과 정리

## 기대 효과
- 콘텐츠 제작 속도 향상
- 비전문가도 쉽게 숏폼 제작 가능
- 시간과 비용 절감
- 개인 창작자와 소상공인에게 실질적 도움 제공

## 향후 확장 계획
- 사용자 맞춤형 스타일 추천 기능
- 브랜드 톤/시각 요소 자동 반영
- 사용자 데이터 기반 콘텐츠 성과 예측
- 플랫폼별 맞춤 업로드 형식 자동 생성
- 다국어 지원 기능 추가

## 프로젝트 활용 사례
- 개인 브랜디드 콘텐츠 제작
- 교육용 짧은 설명 영상 제작
- 마케팅용 숏폼 캠페인 제작
- 소상공인 SNS 홍보 영상 자동 생성

## DORA Metrics 자동 수집
이 프로젝트는 GitHub Actions를 통해 DORA 4대 지표를 자동으로 수집하고, 배포 성과를 시각적으로 확인할 수 있도록 구성합니다. 이를 통해 개발 프로세스의 속도와 안정성을 정량적으로 점검할 수 있으며, AI 기반 콘텐츠 제작 프로젝트에서도 운영 지표를 함께 관리할 수 있습니다.

- Lead Time for Changes
- Deployment Frequency
- MTTR
- Change Failure Rate

### 포함 파일
- `.github/workflows/dora-metrics.yml`
- `github/actions-scripts/compute_dora.py`
- `dashboard/index.html`
- `tools/generate_dashboard_snapshot.py`

### 샘플 대시보드
![DORA Metrics 대시보드 캡처](assets/dora_dashboard_screenshot.png)

### 사용 방법
1. GitHub Actions에서 `DORA Metrics Collector` 워크플로우를 실행합니다.
2. 실행 후 Artifacts에서 `metrics.json`을 다운로드합니다.
3. 로컬에서 `dashboard/index.html`을 브라우저로 열어 대시보드를 확인합니다.
4. `python3 tools/generate_dashboard_snapshot.py`를 실행하면 SVG 스냅샷을 다시 생성할 수 있습니다.

이 자동화 흐름은 최근 30일 동안의 배포 이력, 배포 상태, PR 병합 기록을 기반으로 지표를 계산하고, 결과를 JSON 형태로 저장한 뒤 대시보드와 SVG 스냅샷으로 재사용할 수 있게 설계되었습니다. 특히 배포 빈도, 실패율, 복구 속도, 변경 반영 속도는 운영 품질을 판단하는 핵심 지표로 활용됩니다.

## 결론
ClipForge AI는 AI를 활용해 숏폼 콘텐츠 제작의 복잡한 과정을 단순화하고, 누구나 빠르게 콘텐츠를 만들 수 있게 도와주는 프로젝트입니다. 개발 난이도와 실제 활용성을 모두 고려했을 때, 학기 프로젝트로 적합하며 향후 확장 가능성도 높은 주제입니다.
