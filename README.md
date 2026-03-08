# 🎰 Sports Odds Intelligence — MCP Server

A smart assistant that lets you ask **Claude AI** questions about live sports betting odds in plain English. No coding required once it's set up.

---

## 📖 Table of Contents

1. [What Is This Project?](#what-is-this-project)
2. [Key Concepts Explained](#key-concepts-explained)
3. [How It Works](#how-it-works)
4. [Project Structure](#project-structure)
5. [Setup Guide](#setup-guide)
6. [What You Can Ask Claude](#what-you-can-ask-claude)
7. [Understanding the Output](#understanding-the-output)
8. [FAQ](#faq)

---

## What Is This Project?

This project is a **bridge** between Claude AI and real-time sports betting data.

Normally, Claude has no access to live odds or sports data. This server gives Claude **7 tools** it can use to fetch and analyze real-time betting odds from over 300 bookmakers across 60+ sports.

Once connected, you just talk to Claude naturally:

> *"Show me the Premier League odds for this weekend and tell me which matches look closest"*

Claude will automatically fetch the data, run the analysis, and explain everything to you in plain English.

---

## Key Concepts Explained

### What is MCP?

**MCP (Model Context Protocol)** is a standard that lets AI assistants like Claude use external tools. Think of it like giving Claude a set of superpowers — in this case, the ability to look up sports odds in real time.

Without MCP, Claude can only work with what it already knows. With MCP, Claude can reach out to live APIs and bring back fresh data.

### What are Sports Odds?

Odds represent **how likely a bookmaker thinks an outcome is** and **how much you'd win** if you bet on it.

| Format | Example | What It Means |
|---|---|---|
| **Decimal** | `2.50` | Bet $100, get $250 back (including your $100) |
| **American (+)** | `+150` | Bet $100, profit $150 |
| **American (-)** | `-200` | Bet $200 to profit $100 |

**Lower odds = more likely to happen** (according to the bookmaker).

### What is Implied Probability?

Odds can be converted to a **win percentage**. For example:

- Decimal odds of `2.00` → **50%** implied probability
- Decimal odds of `1.50` → **66.7%** implied probability
- Decimal odds of `4.00` → **25%** implied probability

### What is the Bookmaker Margin (Overround)?

Bookmakers don't offer perfectly fair odds. They build in a **margin** (their profit). If you add up the implied probabilities of all outcomes, it'll total more than 100%.

- **Fair odds**: Home 50% + Away 50% = **100%**
- **Real odds**: Home 52% + Away 53% = **105%** → The extra 5% is the bookmaker's margin

**Lower margins = better value for bettors.** This server can find those tight lines for you.

### What is Line Movement?

When odds **change over time**, it's called line movement:

- **Shortened** (odds went down): More people are betting on this outcome. The bookmaker thinks it's more likely.
- **Drifted** (odds went up): Less confidence in this outcome. Money is going elsewhere.

Tracking line movement tells you **where the smart money is flowing**.

### What is a Value Bet?

A value bet is when you believe the **true probability** of an outcome is higher than what the odds suggest. This server helps you find matches where bookmaker margins are unusually low — these "sharp lines" are closer to true probabilities and offer better value.

---

## How It Works

```
┌──────────────┐     ┌──────────────┐     ┌──────────────┐
│              │     │              │     │              │
│  Claude AI   │────▶│  This Server │────▶│ OddsPapi API │
│  (you chat)  │◀────│  (MCP tools) │◀────│ (live odds)  │
│              │     │              │     │              │
└──────────────┘     └──────────────┘     └──────────────┘
   You ask a          Server fetches       300+ bookmakers
   question           & analyzes data      60+ sports
```

1. **You ask Claude** a question about sports odds
2. **Claude picks the right tool** from this server (e.g., "get upcoming odds")
3. **The server calls OddsPapi** to fetch live data
4. **Analyzers process the data** (calculate probabilities, find value, etc.)
5. **Claude presents the results** in a clear, conversational format

---

## Project Structure

```
mcp-patent-app/
├── server.py          ← The MCP server (defines all 7 tools Claude can use)
├── odds_api.py        ← Talks to the OddsPapi API (fetches raw data)
├── analyzers.py       ← Math & analysis (probabilities, value bets, line tracking)
├── config.json        ← Your API key and default settings
├── requirements.txt   ← Python packages needed
├── test_odds_api.py   ← Test script to verify everything works
└── README.md          ← You're reading this!
```

### What Each File Does

**`server.py`** — The brain. Defines 7 tools that Claude can call:

| Tool | What Claude Uses It For |
|---|---|
| `get_tournaments` | *"What leagues are available?"* |
| `get_upcoming_odds` | *"Show me match odds"* |
| `compare_odds` | *"Analyze these odds deeply"* |
| `detect_value_bets` | *"Find good betting opportunities"* |
| `get_line_movement` | *"How have odds changed?"* |
| `calculate_probabilities` | *"What do these odds mean?"* |
| `get_account_info` | *"How many API calls do I have left?"* |

**`odds_api.py`** — The messenger. Sends requests to OddsPapi and brings back raw data. Handles errors like rate limits and invalid keys.

**`analyzers.py`** — The mathematician. Takes raw odds data and produces:
- Implied win probabilities
- Bookmaker margin percentages
- Value bet alerts (low-margin matches)
- Line movement direction and insights

**`config.json`** — Your settings (see [template below](#step-2-configure-your-api-key)).

---

## Setup Guide

### Prerequisites

- **Python 3.10+** installed
- **Claude Desktop** app installed
- **OddsPapi API key** — get one at [oddspapi.io](https://oddspapi.io)

### Step 1: Install Dependencies

```bash
cd /path/to/this/project
python -m venv venv
source venv/bin/activate   # On Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### Step 2: Configure Your API Key

Copy the template below into a new file called `config.json` in the project root and replace `YOUR_API_KEY_HERE` with your real OddsPapi key:

```json
{
    "server_name": "sports-odds",
    "oddspapi_base_url": "https://api.oddspapi.io/v4",
    "api_key": "YOUR_API_KEY_HERE",
    "default_bookmaker": "pinnacle",
    "default_odds_format": "american",
    "request_timeout": 30
}
```

| Field | Description | Default |
|---|---|---|
| `server_name` | Name used when registering the MCP server | `sports-odds` |
| `oddspapi_base_url` | OddsPapi API base URL | `https://api.oddspapi.io/v4` |
| `api_key` | **Your OddsPapi API key** (required) | — |
| `default_bookmaker` | Bookmaker used when none is specified | `pinnacle` |
| `default_odds_format` | Odds format (`american`, `decimal`) | `american` |
| `request_timeout` | API request timeout in seconds | `30` |

> ⚠️ `config.json` is git-ignored to keep your API key private. Never commit it.

### Step 3: Test It

```bash
python test_odds_api.py
```

You should see tournaments, fixtures, and account info printed successfully.

### Step 4: Connect to Claude Desktop

Edit `%APPDATA%\Claude\claude_desktop_config.json` and add:

```json
{
  "mcpServers": {
    "sports-odds": {
      "command": "wsl",
      "args": [
        "bash", "-c",
        "cd /path/to/this/project && source venv/bin/activate && python server.py"
      ]
    }
  }
}
```

> Replace `/path/to/this/project` with the actual path.

### Step 5: Restart Claude Desktop

Close and reopen the app. You'll see a 🔧 icon with 7 tools available.

---

## What You Can Ask Claude

### 🔍 Getting Started
```
What sports and leagues are available?
```
```
Show me all the soccer tournaments I can get odds for
```

### 📊 Looking Up Odds
```
What are the odds for upcoming Premier League matches?
```
```
Show me basketball odds from DraftKings
```

### 📈 Deep Analysis
```
Analyze the La Liga fixtures — show me implied probabilities
and which teams the market thinks will win
```
```
If a match has odds of Home 1.80, Draw 3.60, Away 4.50 —
break down what that actually means
```

### 💎 Finding Value
```
Scan the Premier League for value bets — where is the
bookmaker's margin lowest?
```
```
Find matches across the top soccer leagues where Pinnacle
has less than 3% margin
```

### 📉 Tracking Line Movements
```
How have the odds moved for this fixture? [paste fixture ID]
Where is the smart money going?
```

### 🔗 Full Breakdown (Multi-Step)
```
Give me a complete pre-match analysis: find the Premier League
fixtures, check the odds, calculate probabilities, look for
value bets, and summarize everything
```

---

## Understanding the Output

### When Claude Shows You Odds

```
Manchester City vs Arsenal
  Home Win: 1.90 (implied 52.6%)
  Draw:     3.50 (implied 28.6%)
  Away Win: 4.20 (implied 23.8%)
  Bookmaker margin: 5.0%
```

**What this tells you:**
- The market thinks Man City is the **favorite** (52.6% chance)
- A draw is considered **unlikely** (28.6%)
- Arsenal winning is the **biggest underdog** (23.8%)
- The bookmaker is taking a **5% cut** on this market

### When Claude Finds a Value Bet

```
⚡ Value Bet Alert: Match X vs Y
  Bookmaker margin: 2.1% (very sharp!)
  Highest odds: Away win at 3.80
```

**What this tells you:**
- A 2.1% margin is **very low** (typical is 5-10%)
- These odds are closer to "true" fair odds
- The away win at 3.80 has the most potential upside

### When Claude Shows Line Movement

```
Home win odds: 2.10 → 1.85 (SHORTENED)
→ Money is flowing toward the home team
```

**What this tells you:**
- Opening odds were 2.10, now they're 1.85
- The odds went **down** = more people betting on home
- This often means sharp/professional bettors like the home team

---

## FAQ

**Q: Is this for actual betting?**
A: This is an **informational tool**. It shows you odds data and analysis. Any betting decisions are yours. Always gamble responsibly.

**Q: How up-to-date is the data?**
A: The data is **real-time** from OddsPapi's API. Odds are updated continuously as bookmakers adjust their lines.

**Q: What bookmakers are supported?**
A: 300+ bookmakers worldwide including Pinnacle, Bet365, DraftKings, FanDuel, BetMGM, William Hill, Unibet, and many more.

**Q: What sports are supported?**
A: Soccer, Basketball, Tennis, Ice Hockey, Handball, and Volleyball on the free tier. Premium plans cover 60+ sports.

**Q: What's a "fixture"?**
A: A fixture is a **scheduled match** between two teams/players. Each fixture has a unique ID you can use to look up odds and line movements.

**Q: What's a "tournament"?**
A: A tournament is a **league or competition** (e.g., Premier League, NBA, ATP Tour). Each has a unique ID. Use `get_tournaments` to browse them.

**Q: How many API calls do I get?**
A: Depends on your OddsPapi plan. Ask Claude *"Check my account info"* to see your limits and usage.
