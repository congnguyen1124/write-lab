# WriteLab for macOS

WriteLab runs on macOS and in a local browser. Practise a complete 60-minute IELTS Academic Writing test or a standalone 40-minute Task 2 essay, then review corrections, a target-band rewrite and study notes.

![WriteLab Task 1 workspace with an interactive line chart, writing sections and the shared exam timer](docs/screenshots/task-1-workspace.png)

## Get started

Open **WriteLab.app** if you already have a build. If you cloned this repository, run the app from source on macOS with Python 3.12.

```zsh
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python main.py
```

To use the same local workspace in a browser, run `.venv/bin/python web.py` from the project folder. Leave Terminal open and press **Control+C** to stop the server. Opening the app icon continues to launch the native window. See [Browser setup and shared data](docs/WEB.md) for the full guide.

WriteLab starts in Vietnamese. Open **Cài đặt** (Settings) with **⌘,** and choose **English** under **Ngôn ngữ** (Language). Select Light, Dark or System under Theme. Both preferences take effect immediately and are saved independently of your GPT connection. The interface uses [vi.json](ui/vi.json) and [en.json](ui/en.json). Switching languages leaves your writing, questions and teacher feedback unchanged.

Try the included Task 1 and Task 2 questions, or open **Lịch sử → Xem bài chấm mẫu** (History → View sample review) to explore scoring and corrections offline.

## Connect a GPT model

Open **Cài đặt** (Settings) with **⌘,**. Choose a connection, select a model, set **Band mục tiêu** (Target band) and click **Lưu cài đặt** (Save settings). The target defaults to 7.0 and guides the rewrite. Your original response is scored independently.

| Connection | Setup |
| --- | --- |
| **Gói ChatGPT** (ChatGPT plan) | Click **Continue with ChatGPT**. Sign in through your browser, grant **Use your ChatGPT plan** if eligible, then return to WriteLab to select an available model. Use **Làm mới model** to refresh the list. |
| **9Router** | Choose **Trên Mac · WriteLab** for the local router or **9Router có sẵn** for an existing server. Follow the setup below. |
| **API Key** | Paste your OpenAI API key and select a GPT model available to your API project. Use the Keychain checkbox to remember the key on this Mac, or leave it unchecked for session-only use. API usage is billed separately. [OpenAI API keys](https://platform.openai.com/api-keys) |

ChatGPT plan eligibility and the model catalogue depend on your account. Each request uses the selected connection. [Sign in with ChatGPT](https://learn.chatgpt.com/docs/sign-in-with-chatgpt)

### Set up 9Router

1. For a local router, run the installer below once from the project directory. It requires Node.js 20.18.1 or later and npm. In WriteLab, choose **Trên Mac · WriteLab** and click **Mở Dashboard** (Open Dashboard).
2. In the Dashboard, open **Providers** and connect a GPT provider that you can use. For an existing router, select **9Router có sẵn** and enter its API address, such as `https://router.example.com/v1`. Plain HTTP is available for loopback addresses.
3. If your router requires authentication, enter the key issued by 9Router. Click **Tải model** (Load models), then select the full model ID, including the provider prefix. The catalogue can include models you cannot access with your current provider.
4. Click **Thử model** (Test model) to send a short JSON probe. This can count toward provider usage. Click **Lưu cài đặt** to use the connection.

```zsh
.venv/bin/python scripts/install_9router.py
```

The local server runs at `127.0.0.1:20128` on demand and stops when WriteLab quits. If a 9Router server already uses that port, choose **9Router có sẵn** with `http://127.0.0.1:20128/v1`. [9Router setup guide](https://github.com/decolua/9router/blob/master/gitbook/content/en/getting-started/quick-start.md)

![9Router settings in WriteLab with connection, model selection and testing controls](docs/screenshots/gpt-connections.png)

## Generate a writing prompt

1. Click **Tạo đề mới** (New test). Choose **Task 1 + Task 2** for a complete 60-minute practice test or **Chỉ Task 2** (Task 2 only) for a 40-minute essay.
2. Enter an optional topic such as *Urban transport*. Choose the Task 2 format or leave it on **Random**. The seven choices cover opinion, discussion, advantages and disadvantages, outweigh questions, problems and solutions, two-part questions, and positive or negative developments. The form previews a typical question for each format.
3. For a full test, choose a line graph, grouped bar chart, table, process diagram, pair of maps or random visual for Task 1. In Task 2 only mode, **Create Task 2** generates just the essay question and its hints in one request. It opens the four-part editor and appears only in Task 2 history.
4. Click **Bắt đầu** (Start) or begin writing to start the countdown. The deadline stays the same if you switch tasks, quit the app or put the Mac to sleep. Drafts save automatically. Press **⌘S** to save immediately.
5. Open **Gợi ý** (Hints) for ideas and prompt paraphrases. Showing and hiding prepared hints works offline. Click **Gửi** (Send) only if you want to ask GPT a follow-up question.
6. Click **Nộp bài** (Submit) to end early. At expiry, WriteLab saves a separate submission. **Xem bài** (View submission) opens the saved text for grading. **Làm lại đề** (Retake) starts a fresh session with the same prompt and duration.

![Creating a standalone Task 2 discussion question](docs/screenshots/task-2-creator.png)

| Task | Writing sections | Suggested time | Minimum words |
| --- | --- | --- | --- |
| Task 1 | Introduction, Overview, Body 1, Body 2 | 20 minutes | 150 |
| Task 2 | Introduction, Body 1, Body 2, Conclusion | 40 minutes | 250 |

**Process diagram** shows a linear sequence or a cycle. Follow the arrows, read each annotation and use **View stage list** to check the order. For a cycle, the final stage leads back to the first.

The **Maps** format shows one area at two different times. The second plan can show a proposed change. Select the expand icon on the visual to see both plans side by side on wide screens. Use **Compare locations** to check each site and road junction. Hints and grading use the same stage and location data as the diagrams.

| Process diagram | Maps |
| --- | --- |
| [![A glass bottle recycling process with numbered stages](docs/screenshots/task-1-process.png)](docs/screenshots/task-1-process.png) | [![Two maps comparing Westford in 2000 and 2025](docs/screenshots/task-1-maps.png)](docs/screenshots/task-1-maps.png) |

Hover over a chart to inspect values and use **Xem bảng số liệu** (View data table) to read the exact figures. The paper icon by the word count imports an essay split into four paragraphs. The expand icon opens focus mode.

![Task 2 with a writing outline and the on-demand hints panel](docs/screenshots/writing-hints.png)

## Grade your own Task 2 essay

Open **Chấm bài** (Grade essay) in the top navigation. Paste the English question in the left field and the complete essay in the right field. You can paste any number of paragraphs. Click **Save** to add it to Task 2 history or **Grade essay** to save and review it. Confirm the grading request to send your work to the selected provider.

Imported essays are untimed and independent of practice sets. Your existing practice timer continues in the background. **Practice** returns to that set. Each saved imported essay keeps its question for subsequent grading attempts. Choose **New essay** to enter a different question.

## Grade, revise and study

Click **Chấm bài** (Grade essay) below the writing area to grade the current draft, or grade the submitted version from **Xem bài**. WriteLab estimates bands for Task Achievement or Task Response, Coherence and Cohesion, Lexical Resource, and Grammatical Range and Accuracy. Each task band averages its four criteria. The combined estimate weights Task 2 twice as heavily as Task 1 and uses the latest grades for each task. [IELTS Academic Writing format](https://ielts.org/take-a-test/test-types/ielts-academic-test/ielts-academic-format-writing)

The original question is visible across review tabs. For Task 1, check figures, process stages or map features alongside your work. You can switch to the corresponding text view or enlarge the visual. **Hide question** makes more space for the review.

- **Sửa từng lỗi** (Corrections) highlights original passages. Click a criterion to filter, click a highlight to see the explanation and proposed replacement in context, or use **Thử thay trong bài** to preview a correction. **Dùng làm bản nháp** applies previewed corrections to your draft after confirmation.
- **Gợi ý nâng band** (Band improvement) gives a next step for each criterion. **Bài viết band …** opens the English rewrite for your target band. Click a highlighted expression to see its meaning and an example.
- **Ghi chú** (Study notes) groups issues, vocabulary and collocations, and grammar. Check off items as you study them or copy the full set. WriteLab saves your progress for each grading attempt.

![Grading view with criterion bands, highlighted passages and suggested corrections](docs/screenshots/grading-feedback.png)

![Study notes with useful collocations, Vietnamese explanations and English examples](docs/screenshots/study-notes.png)

## Find past work and customise prompts

Open **Lịch sử** (History) or press **⌘Y**. Choose Task 1 or Task 2 and search by title, topic, question or essay text. Click a question card to see its drafts, submissions and grades. Writing time covers the time spent in the active editor during a timed session. A dash means that no duration was recorded.

- **Xem lại** (Review) opens the selected version with its scores and study progress.
- **Viết lại** (Rewrite) starts a fresh attempt from a blank page or a copy of the selected text.
- **Chấm lại** (Regrade) grades the selected snapshot again using your current model and target. The existing grades and current draft are preserved.

Use **⌘F** to find text on the current page, including inside writing fields. Select a phrase first to search for it immediately. The active match has an orange outline. Search tolerates extra spaces, Vietnamese text without accents and curly or straight apostrophes. Press **Return** or **⌘G** for the next match, **Shift + Return** or **⇧⌘G** for the previous match, and **Esc** to close.

![Practice history showing saved drafts and a sample result](docs/screenshots/practice-history.png)

Edit the exam brief and teacher style from Settings or open the local copies in `~/Library/Application Support/WriteLab/`.

| Bundled prompt | Purpose |
| --- | --- |
| [exam_generation.md](prompts/exam_generation.md) | Practice questions, visual formats and topic selection |
| [teacher_profile.md](prompts/teacher_profile.md) | Teaching voice and target-band rewrites |
| [grading.md](prompts/grading.md) | Scoring, corrections and study notes |
| [writing_hints.md](prompts/writing_hints.md) | Outlines, paraphrases and follow-up hints |

When upgrading, WriteLab uses the English defaults for untouched legacy templates and carries edited templates over to the English filenames.

Drafts, submissions and grades live in local SQLite storage. Quit WriteLab and stop the web server before backing up `writing.sqlite3`, `exam_generation.md` and `teacher_profile.md` from the application-support folder. Keep `ChatGPT/` and the separate `WriteLab-9Router/` folder on the Mac, as they can contain account credentials. Requests for generation, follow-up help or grading send the relevant task data to the selected GPT service. Grading also sends the essay.

## Build the macOS app

```zsh
.venv/bin/python -m pip install -r requirements-build.txt
./scripts/build.sh
open dist/WriteLab.app
```

The build script produces an ad hoc-signed local build. To install it in `~/Applications`, quit WriteLab with **⌘Q** and run the installer from the project directory.

```zsh
.venv/bin/python scripts/install.py
open "$HOME/Applications/WriteLab.app"
```

Run the checks below from the project directory. The screenshot command prints the temporary output folder and uses the real desktop view with disposable sample data.

```zsh
.venv/bin/python -m unittest discover -v
.venv/bin/python -m tests.native
.venv/bin/python -m tests.visual --showcase
.venv/bin/python -m tests.visual --features
```
