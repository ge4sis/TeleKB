# 🚀 TeleKB (Telegram Knowledge Base)

[![Python 3.8+](https://img.shields.io/badge/python-3.8+-blue.svg)](https://www.python.org/downloads/)
[![Gemini API](https://img.shields.io/badge/AI-Gemini-orange.svg)](https://aistudio.google.com/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

**TeleKB** is a powerful local GUI application designed to transform your Telegram subscriptions into a structured, searchable, and translated personal knowledge base. It fetches messages from channels and groups, identifies foreign languages, and uses **Google Gemini AI** to provide high-quality Korean translations—all saved as neat Markdown files.

---

## ✨ Key Features

*   **🔄 Multi-device Synchronization (New!)**: Seamlessly sync your channel list and collection progress across multiple devices using your GitHub-managed output directory. No more duplicate messages or missing history!
*   **📂 Intelligent Markdown Export**: Saves messages in a clean `YYYY-MM/channel_YYYYMMDD.md` structure. Preserves original formatting, hyperlinks, and media links.
*   **🤖 AI-Powered Translation**: Automatically detects non-Korean text and provides context-aware translations via **Google Gemini**.
*   **🖼️ Media Archiving**: Automatically downloads images from messages and links them directly within your Markdown files, with configurable size limits (default 5 MB) for Git-friendly storage.
*   **🛠️ Simple Channel Management**: A user-friendly GUI to add, remove, and manage your source channels without touching the database.
*   **🔐 Privacy First**: Your Telegram session and database stay local. Your data, your rules.

---

## 📡 Multi-device Sync: How it Works

TeleKB now includes a robust synchronization system designed for users who manage their files via **GitHub**, **Dropbox**, or **Google Drive**.

1.  **Shared State**: A `sync_state.json` file is automatically created in your selected **Output Directory**.
2.  **Seamless Continuity**: When you run TeleKB on a new machine, it reads this JSON file to automatically add your channels and resume from the exact last message collected on other devices.
3.  **Conflict-Free**: The local database handles binary storage, while the JSON ensures text-based, Git-friendly synchronization of metadata.

---

## 🛠️ Installation

1.  **Clone the repository**:
    ```bash
    git clone https://github.com/your-repo/TeleKB.git
    cd TeleKB
    ```
2.  **Install dependencies**:
    ```bash
    pip install -r TeleKB/requirements.txt
    ```

## ⚙️ Configuration

1.  Create a `.env` file in the root directory (refer to `.env.template`).
2.  Add your credentials:
    ```ini
    API_ID=12345678
    API_HASH=your_telegram_hash
    GEMINI_API_KEY=your_gemini_key
    ```
    *   *Get Telegram keys at [my.telegram.org](https://my.telegram.org)*
    *   *Get Gemini keys at [Google AI Studio](https://aistudio.google.com/)*

---

## 🚀 Usage

1.  **Start the App**: `python main.py`
2.  **Configure Settings in GUI**:
    *   **Output Directory**: Choose the folder you sync with GitHub/Cloud storage.
    *   **Max Image Size (MB)** *(default: `5`)*:
        *   Images exceeding this limit fall back to a smaller available resolution within the limit; if none fits, the download is skipped and a notice is recorded in Markdown.
        *   Set to `0` to disable image downloads completely (no image sections or notices are written to Markdown).
        *   Settings are automatically saved to `settings.json` (ignored by Git).
3.  **Manage Channels**: Add your favorite Telegram channels.
4.  **Run Collection**: Click the button and watch your knowledge base grow!

---

⭐ **If you find this useful, please [give it a star](https://github.com/ge4sis/TeleKB)! It helps our project grow.**

---

# 🇰🇷 TeleKB (Telegram Knowledge Base) - 한국어 가이드

**TeleKB**는 텔레그램 구독 정보를 체계적이고 검색 가능한 개인 지식 베이스로 변환해주는 로컬 GUI 애플리케이션입니다. 채널과 그룹의 메시지를 수집하고 외국어를 판별한 뒤, **Google Gemini AI**를 통해 고품질의 한국어 번역을 생성하여 깔끔한 Markdown 파일로 저장합니다.

---

## ✨ 주요 기능

*   **🔄 기기 간 동기화 (최신!)**: GitHub 등으로 관리하는 출력 폴더를 통해 채널 목록과 수집 진행 상황을 여러 기기에서 손쉽게 동기화합니다. 더 이상 메시지 중복이나 누락을 걱정할 필요가 없습니다.
*   **📂 스마트 Markdown 내보내기**: `YYYY-MM/채널명_YYYYMMDD.md` 구조로 깔끔하게 저장하며, 원본 서식·하이퍼링크·미디어 링크를 그대로 보존합니다.
*   **🤖 AI 자동 번역**: 한국어가 아닌 텍스트를 자동으로 감지하여 **Google Gemini**가 문맥에 맞는 자연스러운 한국어로 번역합니다.
*   **🖼️ 미디어 아카이빙**: 메시지 내 이미지를 자동 다운로드하고 Markdown 문서 내에 로컬 링크로 삽입합니다. Git 저장소 용량 관리를 위해 설정 가능한 크기 제한(기본 5MB)을 지원합니다.
*   **🛠️ 직관적인 채널 관리**: 데이터베이스를 직접 다루지 않고도 GUI에서 소스 채널을 손쉽게 추가, 제외, 관리할 수 있습니다.
*   **🔐 프라이버시 우선**: 텔레그램 세션과 로컬 데이터베이스는 모두 사용자의 PC에만 보관됩니다.

---

## 📡 기기 간 동기화 작동 방식

**GitHub**, **Dropbox**, **Google Drive** 등으로 출력 폴더를 관리하는 사용자를 위해 설계된 동기화 시스템입니다.

1.  **상태 공유**: 선택한 **Output Directory**에 `sync_state.json` 파일이 자동으로 생성됩니다.
2.  **끊김 없는 이어하기**: 다른 기기에서 TeleKB를 실행하면 이 JSON 파일을 읽어 채널 목록을 자동 등록하고, 이전 기기에서 마지막으로 수집한 메시지 바로 다음부터 이어서 수집합니다.
3.  **충돌 최소화**: 로컬 바이너리 데이터는 SQLite DB가 담당하고, 텍스트 기반 JSON으로 메타데이터를 관리해 Git 환경에서도 충돌 걱정 없이 안전하게 동기화할 수 있습니다.

---

## 🛠️ 설치 방법

1.  **저장소 클론**:
    ```bash
    git clone https://github.com/ge4sis/TeleKB.git
    cd TeleKB
    ```
2.  **의존성 패키지 설치**:
    ```bash
    pip install -r TeleKB/requirements.txt
    ```

## ⚙️ 환경 설정

1.  프로젝트 루트 디렉토리에 `.env` 파일을 생성합니다. (`.env.template` 참고)
2.  발급받은 API 키를 입력합니다:
    ```ini
    API_ID=12345678
    API_HASH=your_telegram_hash
    GEMINI_API_KEY=your_gemini_key
    ```
    *   *텔레그램 API 키 발급: [my.telegram.org](https://my.telegram.org)*
    *   *Gemini API 키 발급: [Google AI Studio](https://aistudio.google.com/)*

---

## 🚀 사용 방법

1.  **앱 실행**: `python main.py`
2.  **GUI에서 기본 설정 지정**:
    *   **Output Directory**: GitHub 또는 클라우드 스토리지와 동기화할 출력 폴더를 지정합니다.
    *   **Max Image Size (MB)** *(기본값: `5`)*:
        *   원본 이미지가 제한을 초과하면 제한 이내의 가장 큰 축소 버전으로 대체 다운로드하며, 대체 버전이 없으면 스킵하고 Markdown에 안내 문구를 남깁니다.
        *   `0`으로 설정하면 이미지 다운로드를 완전히 비활성화하며, Markdown에도 이미지 섹션이나 스킵 안내를 기록하지 않습니다.
        *   설정한 값은 `settings.json`에 자동 저장됩니다(`.gitignore` 대상).
3.  **채널 관리**: **Channel Management**에서 수집할 텔레그램 채널을 추가합니다.
4.  **수집 실행**: **Run Collection** 버튼을 누르면 수집 및 번역이 시작됩니다.

---

## 📄 License
MIT License. 상세 내용은 [LICENSE](LICENSE) 파일을 확인하세요.

---

🌟 **이 프로젝트가 도움이 되었다면 [여기에서 Star](https://github.com/ge4sis/TeleKB)를 눌러 응원해 주세요! 프로젝트가 지속되는 데 큰 힘이 됩니다.**
