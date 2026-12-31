<p align="center">
  <img src="assets/banner.png" alt="BeyondAliSEO. Find what holds your site back. Fix it. An open-source SEO skill for AI assistants." width="100%">
</p>

<p align="center">
  <a href="https://github.com/BeyondAli/beyondaliseo/releases/latest"><img src="https://img.shields.io/github/v/release/BeyondAli/beyondaliseo?style=flat-square&color=0E7C66&label=release" alt="Latest release"></a>
  <a href="https://github.com/BeyondAli/beyondaliseo/actions/workflows/tests.yml"><img src="https://img.shields.io/github/actions/workflow/status/BeyondAli/beyondaliseo/tests.yml?branch=main&style=flat-square&label=tests" alt="Test status"></a>
  <img src="https://img.shields.io/badge/python-3.10%2B-101828?style=flat-square" alt="Python 3.10 or newer">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-101828?style=flat-square" alt="MIT license"></a>
</p>

<p align="center">
  <a href="#quick-start">Quick start</a> ·
  <a href="#what-you-can-ask">What you can ask</a> ·
  <a href="#see-a-report">See a report</a> ·
  <a href="#how-it-works">How it works</a> ·
  <a href="docs/README.md">Docs</a>
</p>

**BeyondAliSEO gives your AI assistant a real website crawler and step-by-step SEO playbooks.** Give it a web address. It reads the pages, tells you what to fix first and why, and writes the words. It works with Claude, ChatGPT, Codex, Cursor and other assistants that support skills.

- **Free to use.** No API key, account or paid SEO tool needed.
- **Shows its evidence.** Every finding names the page, what was seen and how to check the fix.
- **Honest about gaps.** Pages it could not read are reported as unknown, not as problems.
- **You stay in control.** An audit never changes your site. Edits are reviewed and backed up first.

## Quick start

**In a chat app, no terminal needed**

1. Download [beyondaliseo-work.zip](https://github.com/BeyondAli/beyondaliseo/releases/latest/download/beyondaliseo-work.zip).
2. Upload it in your assistant's Skills settings.
3. Start a new chat and ask:

> Use BeyondAliSEO to review https://example.com and give me three fixes I can check.

**In Claude Code, with the full crawler**

```sh
git clone https://github.com/BeyondAli/beyondaliseo.git
cd beyondaliseo
python3 scripts/install_skill.py --host claude-code --setup
```

For Codex, use `--host codex`. Cursor and other apps are covered in the [installation guide](docs/agent-installation.md).

**On the command line**

```sh
python3 scripts/setup.py --with-browser
python3 scripts/run.py crawl https://example.com --include-www --out ../client-runs/example
```

Open `report.md` in the output folder. On Windows, use `py -3` instead of `python3`.

## What you can ask

| You want | Try asking |
|---|---|
| **A full audit** | "Audit example.com and tell me the five most useful fixes." |
| **Better content** | "Rewrite my service page around the questions customers ask." |
| **AI search visibility** | "Can AI assistants read and understand my main pages?" |
| **Competitor gaps** | "Find up to five real competitors and show what they cover that we don't." |
| **Local SEO** | "Review our location pages and Google Business Profile plan." |
| **Backlink ideas** | "Suggest relevant places to contribute, and what to write for each." |
| **Changes made safely** | "Apply the agreed fixes, keep the design, and show me what changed." |
| **A client report** | "Turn this audit into a branded PDF." |

## See a report

<p align="center">
  <img src="assets/report-preview.png" alt="Four pages from a BeyondAliSEO PDF report: cover, research scope, a finding with its evidence and check, and a 90-day plan." width="100%">
</p>

<p align="center"><sub>Real report output for a fictional business. Exported as PDF and HTML.</sub></p>

## How it works

```mermaid
flowchart LR
    A[Web address] --> B[Crawl pages<br/>and render JavaScript]
    B --> C[Save evidence<br/>and check coverage]
    C --> D[Understand<br/>the business]
    D --> E[Prioritised fixes<br/>and finished copy]
    E --> F[Report or<br/>approved edits]
    F -. recheck .-> B
```

| Part | What it does |
|---|---|
| **Crawler** | Reads sitemaps, HTML and JavaScript pages. Follows robots.txt and can resume. |
| **Checks** | Titles, headings, canonicals, redirects, broken links, structured data, language tags, images and duplicates. |
| **Playbooks** | Step-by-step guides for audits, keywords, content, local SEO, AI search and authority. |
| **Reports** | Branded PDF and HTML, plus CSV and JSON for your own tools. |
| **Safe editing** | Stages a change, shows the difference, keeps a backup, checks the result and can undo it. |

## Optional: add real search data

A crawl cannot tell you search volumes, rankings or total backlinks. If you have a [DataForSEO](https://dataforseo.com/) account, BeyondAliSEO can fetch them:

```sh
python3 scripts/run.py data keywords --keyword "emergency plumber" \
  --location "United Kingdom" --out ../client-runs/volumes
```

This only **previews** the request. Nothing is sent or billed until you add `--confirm-paid`. See [paid data](docs/paid-data.md).

## What it can't do

- Guarantee rankings, traffic or mentions in AI answers.
- Measure search volumes, rankings or full backlink totals without a data provider.
- Get past logins, CAPTCHAs or sites that block crawlers.

## Questions

<details>
<summary><b>Is it really free?</b></summary>

Yes. BeyondAliSEO is free under the MIT license. Your AI assistant's own plan or usage costs still apply, and the DataForSEO add-on uses your paid account.
</details>

<details>
<summary><b>Will it change my website?</b></summary>

Not during an audit. Editing is a separate step that you approve, and each change is backed up first.
</details>

<details>
<summary><b>A JavaScript page came back empty. What now?</b></summary>

Run setup with `--with-browser`. For slow pages, start a new output folder with `--timeout 60`.
</details>

<details>
<summary><b>Where does my data go?</b></summary>

Crawls and reports are saved on the computer that runs them. Text your assistant reads is handled under that assistant's own privacy terms.
</details>

## Contributing

Bug reports and focused improvements are welcome. Start with [CONTRIBUTING.md](CONTRIBUTING.md), or [open an issue](https://github.com/BeyondAli/beyondaliseo/issues). Report security problems [privately](SECURITY.md).

## License

Maintained by [Ali](https://github.com/BeyondAli). Released under the [MIT license](LICENSE). See [third-party notices](THIRD_PARTY_NOTICES.md) for the libraries it uses.
