# AI Social Media Agent – Khadejah Collection

## 1. Project Overview

The AI Social Media Agent is a Python application that helps Khadejah Collection create social media content.

It uses AI to generate posts for LinkedIn, X (Twitter), and Instagram. It can also read information from a website link, check the quality of posts, improve weak posts, generate a matching campaign image, and send everything for human approval.

The main goal is to make social media content creation easier while keeping the brand's writing style consistent.

## 2. Main Features

- **Text or Website Input:** Enter a content idea or a website URL.
- **Website Content Extraction:** Automatically extracts readable text from a webpage.
- **AI Post Generation:** Creates posts for LinkedIn, X, and Instagram.
- **Brand Voice Learning:** Uses real Khadejah Collection captions as writing examples.
- **Rule-Based Evaluation:** Checks post length, banned words, and calls to action.
- **AI Brand Evaluation:** Evaluates posts for elegance, professionalism, product relevance, and brand style.
- **Automatic Post Improvement:** Rewrites posts when their evaluation score is below 7/10.
- **Image Generation:** Generates a campaign image using Pollinations.
- **Human Approval:** Sends the posts and image through email for approval.
- **Approval and Rejection:** Approved posts are saved. Rejected or expired campaign images are deleted.

## 3. Technologies Used

- Python
- Groq API
- OpenAI-compatible GPT-OSS model through Groq
- Pollinations Image API
- HTML Parser
- JSON
- SMTP / Email
- Python Virtual Environment

## 4. How the Project Works

1. The user enters a content idea or website URL.
2. If a URL is provided, the application extracts website content.
3. Groq generates three social media posts.
4. The application checks the posts using rule-based evaluation.
5. AI evaluates the brand voice and writing quality.
6. Posts with an average score below 7/10 are automatically improved.
7. Improved posts are evaluated again.
8. A campaign image is generated.
9. Posts and the image are sent to a human for approval.
10. Approved posts are saved. Rejected posts do not proceed.

## 5. Project Workflow

![Project Workflow](screenshots/project-workflow.png)

## 6. Project Screenshots

### Generated Social Media Posts

![Generated Posts](screenshots/generated-posts.png)

### Evaluation Results

![Evaluation Results](screenshots/evaluation-results.png)

### Human Approval Email

![Approval Email](screenshots/approval-email.png)

### Generated Campaign Image

![Campaign Image](screenshots/campaign-image.png)

## 7. Installation and Setup

Follow these steps to run the project on a new computer.

### Step 1: Install Python

Install Python 3.10 or a compatible version supported by the project dependencies.

### Step 2: Clone the Repository

```bash
git clone YOUR_GITHUB_REPOSITORY_LINK
cd ai-social-media-agent
```

### Step 3: Create a Virtual Environment

```bash
python -m venv .venv
```

Activate it on Windows:

```powershell
.venv\Scripts\Activate.ps1
```

### Step 4: Install Dependencies

```bash
pip install -r requirements.txt
```

### Step 5: Configure Environment Variables

Create a `.env` file in the project folder.

Add your own API and email configuration using the variable names and format provided in `.env.example`.

Never upload your real API keys or email passwords to GitHub.

### Step 6: Run the Application

```bash
python main.py
```

Enter a content idea or a website URL when asked.

## 8. Evaluation Method

The project uses two types of evaluation.

### Rule-Based Evaluation

The application checks:

- Whether a post exists.
- Whether it follows the platform character limit.
- Whether it contains banned words.
- Whether it includes a call to action.

### AI-Based Evaluation

The AI evaluates:

- Elegance
- Trustworthiness
- Welcoming tone
- Professionalism
- Product relevance
- Natural writing
- Similarity to the brand's writing style

Each platform receives an evaluation score. If the average score is below 7/10, the application attempts to improve that platform's post.

After improvement, the posts are evaluated again.

## 9. Testing Results

The application was tested using 10 different content ideas related to Khadejah Collection.

### Initial Test Run

The first test run passed 3 out of 10 ideas.

- Total tests: 10
- Passed: 3
- Failed or needed review: 7
- Pass rate: 30%

### Final Test Run

After improving the application, the final test run passed all 10 ideas.

- Total tests: 10
- Passed: 10
- Failed or errors: 0
- Pass rate: 100%

### Test Results Comparison

| Measurement | Initial Run | Final Run |
|---|---:|---:|
| Total tests | 10 | 10 |
| Passed | 3 | 10 |
| Failed or errors | 7 | 0 |
| Pass rate | 30% | 100% |

### Evaluation Checklist

Each generated social media post is checked for:

- Post existence
- Platform character limit
- Banned words
- Call to action

The test script runs all 10 content ideas and saves the results in `test_results.json`.

The initial results are preserved locally in `test_results_first_run.json` for comparison.

**Important:** These results measure the automated rule-based content checks. They do not mean that every generated post is guaranteed to be factually perfect or ready to publish. Human review is still required for brand tone and content accuracy.

### Pass Rate Calculation

Pass Rate = (Passed Tests / Total Tests) × 100

Final Pass Rate = (10 / 10) × 100 = **100%**
## 10. Important Project Decisions

### Why Groq?

Groq was selected for AI text generation because it provided a suitable option within the project's free-usage requirements.

### Why Pollinations?

Pollinations was selected for campaign image generation to avoid requiring a paid image-generation service.

### Why Both Rule-Based and AI Evaluation?

Rule-based checks are useful for clear requirements such as character limits and banned words. AI evaluation helps assess writing quality and brand voice.

Using both provides a more complete evaluation.

### Why Human Approval?

AI-generated content should not be published automatically without review. Human approval gives the user final control over the content.

### Why Automatic Improvement?

Instead of accepting weak posts, the application attempts to improve posts that receive an average score below 7/10.

## 11. Project Limitations

- Website extraction depends on the webpage being accessible and containing readable HTML.
- Some websites may block automatic content extraction.
- AI-generated content can still require human editing.
- Generated images may contain visual imperfections.
- API services may have free-tier usage limits.
- Human approval is required before posts proceed to the approved stage.

## 12. Security

- API keys and email passwords are stored in environment variables.
- The `.env` file is excluded from Git.
- Real credentials should never be committed to the repository.

## 13. Future Improvements

- Support more social media platforms.
- Improve image quality.
- Add more real brand writing examples.
- Add scheduling and direct social media publishing.
- Improve website content extraction.

## 14. Demo Video

**Project demonstration:** [Add your demo video link here]

The video will demonstrate the complete workflow, including input, post generation, evaluation, automatic improvement, image generation, and human approval.

## 15. Author

**Project:** AI Social Media Agent  
**Brand:** Khadejah Collection  
**Language:** Python