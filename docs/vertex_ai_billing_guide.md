# How Vertex AI Billing Works (Plain-English Guide)

Vertex AI is **pay-as-you-go**—there is no monthly subscription fee, and you only pay for what you actually send and receive. However, **the same prompt can cost very different amounts depending on what the AI decides to do.**

---

## 1. The Core Unit: Tokens

AI models do not bill per "question" or per "API call." They bill by **tokens** (roughly 1 token ≈ ¾ of an English word, or ~4 characters).

There are three types of tokens that affect your bill:
* **Input tokens (cheap):** Everything you send *to* the model—your prompt, system instructions, chat history, and any PDF chunks retrieved via RAG.
* **Output tokens (4x–8x more expensive):** Everything the model writes *back* to you.
* **Reasoning / "Thinking" tokens (billed as output):** When a model "thinks" step-by-step before answering, those hidden thinking tokens are billed at the **output** rate.

---

## 2. Why One Prompt Can Cost More or Less

If you type a short prompt like *"Summarize the ACEP wind reports,"* the final cost depends on the **chain of actions** triggered behind the scenes:

1. **Tool Calls & Loops:** If an AI agent decides to run 5 searches instead of 1, each step sends the previous conversation + search results back to the model as **input tokens**, multiplying the total cost.
2. **How Much Text It Reads (Context):** Pulling 2 paragraphs from a PDF costs fractions of a cent. Pulling 50 pages into the prompt costs much more.
3. **Which Model It Uses:** A lightweight model (like Flash-Lite) can be **10x–15x cheaper** per token than a flagship reasoning model (like Gemini 4).
4. **Extra Features:** Features like Google Search Grounding (free up to a daily limit, then billed per 1,000 requests) or always-on deployed endpoints (billed per hour even when idle) add separate charges on top of tokens.

---

## 3. What Costs Money in *This* Repo (`acep-devops-2022`)

We use the **Antigravity (`agy`) CLI** for all agent work, but how a prompt is billed depends on which billing mode is active inside `agy` (plus our BigQuery ML pipeline):

| Workflow / Mode | Who Pays? | What Triggers a Charge? |
| :--- | :--- | :--- |
| **`agy` CLI — University / Subscription Mode** | **University of Alaska** (`$0.00` to our GCP project) | Covered by institutional quota; does not bill `acep-devops-2022`. |
| **`agy` CLI — Vertex AI (Pay-As-You-Go) Mode** | **Our GCP Project** (`acep-devops-2022`) | Every prompt, file read, tool-call loop, and output/thinking token billed at the Vertex AI model rates below. |
| **BigQuery ML (`text-embedding-005`)** | **Our GCP Project** (`acep-devops-2022`) | Running `ML.GENERATE_EMBEDDING` (indexing PDFs) or `VECTOR_SEARCH` (embedding a search query). Input-only—`$0.00` output tokens. |

> **Key Takeaway:** Switching `agy` to Vertex AI Pay-As-You-Go is where prompt costs can vary the most—an agent running a multi-step loop on a flagship model bills significantly more than a single-turn query on Flash-Lite. Meanwhile, BigQuery ML embeddings (`text-embedding-005`) have no output tokens and cost pennies for our ~1 MB dataset.
---

## 4. Reference Model Pricing (Pay-As-You-Go)

*Prices are per **1 million (1M) tokens** on Google Cloud Vertex AI (subject to change; check official docs below for live rates).*

### Embedding Models (Used for RAG / Search)
| Model | Input Price (per 1M tokens) | Output Price | Best For |
| :--- | :--- | :--- | :--- |
| **`text-embedding-005`** *(Used in ARCTIC)* | **~$0.025** | **$0.00** | Text-only PDF search & BigQuery ML RAG |
| **Gemini Embedding 2** | **$0.20** (text) / **$0.45** (images) | **$0.00** | Multimodal search (text + images/video) |

### Generative / Chat Models (If Added in Phase 2)
| Model | Input (per 1M tokens) | Output + Reasoning (per 1M tokens) | Best For |
| :--- | :--- | :--- | :--- |
| **Gemini 3.1 Flash-Lite** | **$0.25** | **$1.50** | High-volume, simple extraction & classification |
| **Gemini 3.8 Flash** | **$0.75** *(promo)* / **$1.50** *(std)* | **$3.75** *(promo)* / **$7.50** *(std)* | Fast everyday reasoning & summarization |
| **Gemini 3.1 Pro Preview** | **$2.00** | **$12.00** | Complex analysis & multi-step coding |
| **Gemini 4 Argon / Carbon** | **$4.00** | **$20.00** | Flagship reasoning & hardest tasks |

*(Note: Batch processing and cached inputs offer significant discounts—often 50%–90% off standard input rates.)*

---

## 5. Official Google Cloud Pricing Docs

Always verify live rates against Google's official pricing pages before scaling to production:

* **Vertex AI / Model Garden Pricing (Live Rates):** https://cloud.google.com/model-garden/pricing
* **Vertex AI Generative AI Pricing:** https://cloud.google.com/vertex-ai/generative-ai/pricing
* **BigQuery Pricing (Queries & Storage):** https://cloud.google.com/bigquery/pricing
* **Cloud Storage (GCS) Pricing:** https://cloud.google.com/storage/pricing
* **Google Cloud Pricing Calculator:** https://cloud.google.com/products/calculator
