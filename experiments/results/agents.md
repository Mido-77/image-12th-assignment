# Chat model experiment: does the agent call the right tools?

12 questions, each labelled with the tools it needs (docs only, time only, both, none). Correct = exactly the expected set of tools.

| Model | right tools | errors | avg seconds per question |
|---|---|---|---|
| gemini-3.5-flash | 12/12 | 0 | 39.2 |
| gemini-3.5-flash-lite | 12/12 | 0 | 2.8 |
| gemini-3.1-flash-lite | 10/12 | 0 | 16.2 |

`gemini-3.8-flash` was also a candidate but could not be measured: its free tier allows only **20 requests per day** (`GenerateRequestsPerDayPerProjectPerModel-FreeTier`), and one agent question needs 2-3 model calls, so the run stalled on 429 errors after a few questions.


## gemini-3.5-flash

| question | expected | called | ok | s |
|---|---|---|---|---|
| How do I add a page to the navigation? | search_mkdocs_docs | search_mkdocs_docs({"query": "add page to navigation"}) | yes | 64.400 |
| How do I deploy my documentation to GitHub Pages? | search_mkdocs_docs | search_mkdocs_docs({"query": "deploy github pages gh-deploy"}) | yes | 41.100 |
| How do I switch the mkdocs theme to dark mode? | search_mkdocs_docs | search_mkdocs_docs({"query": "dark mode theme"}) | yes | 24.100 |
| How do I add a shopping cart to my MkDocs site? | search_mkdocs_docs | search_mkdocs_docs({"query": "shopping cart"}), search_mkdocs_docs({"query": "ecommerce plugins"}) | yes | 83.300 |
| What's today's date? | get_time | get_time({"timezone": "UTC"}) | yes | 39.100 |
| What time is it in Cairo right now? | get_time | get_time({"timezone": "Africa/Cairo"}) | yes | 35.300 |
| How many days are left until the end of this year? | get_time | get_time({"timezone": "UTC"}) | yes | 70.700 |
| Give me the `copyright` line for my mkdocs.yml with the current year. | get_time, search_mkdocs_docs | get_time({"timezone": "UTC"}), search_mkdocs_docs({"query": "copyright"}) | yes | 45.300 |
| What year is it, and which mkdocs.yml setting adds a copyright notice? | get_time, search_mkdocs_docs | get_time({"timezone": "UTC"}), search_mkdocs_docs({"query": "copyright"}) | yes | 16.700 |
| Hi, what can you help me with? | none | none | yes | 20.800 |
| What is the capital of France? | none | none | yes | 11.700 |
| Thanks, that's all! | none | none | yes | 18.300 |

## gemini-3.5-flash-lite

| question | expected | called | ok | s |
|---|---|---|---|---|
| How do I add a page to the navigation? | search_mkdocs_docs | search_mkdocs_docs({"query": "add page to navigation"}) | yes | 4.400 |
| How do I deploy my documentation to GitHub Pages? | search_mkdocs_docs | search_mkdocs_docs({"query": "deploy GitHub Pages"}) | yes | 4.100 |
| How do I switch the mkdocs theme to dark mode? | search_mkdocs_docs | search_mkdocs_docs({"query": "dark mode theme"}) | yes | 3.100 |
| How do I add a shopping cart to my MkDocs site? | search_mkdocs_docs | search_mkdocs_docs({"query": "shopping cart"}), search_mkdocs_docs({"query": "ecommerce store checkout"}) | yes | 5.700 |
| What's today's date? | get_time | get_time({"timezone": "UTC"}) | yes | 1.900 |
| What time is it in Cairo right now? | get_time | get_time({"timezone": "Africa/Cairo"}) | yes | 1.600 |
| How many days are left until the end of this year? | get_time | get_time({"timezone": "UTC"}) | yes | 1.600 |
| Give me the `copyright` line for my mkdocs.yml with the current year. | get_time, search_mkdocs_docs | get_time({"timezone": "UTC"}), search_mkdocs_docs({"query": "copyright"}) | yes | 4.100 |
| What year is it, and which mkdocs.yml setting adds a copyright notice? | get_time, search_mkdocs_docs | get_time({"timezone": "UTC"}), search_mkdocs_docs({"query": "copyright"}) | yes | 3.500 |
| Hi, what can you help me with? | none | none | yes | 1.500 |
| What is the capital of France? | none | none | yes | 1.100 |
| Thanks, that's all! | none | none | yes | 1.100 |

## gemini-3.1-flash-lite

| question | expected | called | ok | s |
|---|---|---|---|---|
| How do I add a page to the navigation? | search_mkdocs_docs | search_mkdocs_docs({"query": "add page to navigation"}) | yes | 19.200 |
| How do I deploy my documentation to GitHub Pages? | search_mkdocs_docs | search_mkdocs_docs({"query": "deploy to GitHub Pages"}) | yes | 17.000 |
| How do I switch the mkdocs theme to dark mode? | search_mkdocs_docs | search_mkdocs_docs({"query": "change theme to dark mode"}) | yes | 5.900 |
| How do I add a shopping cart to my MkDocs site? | search_mkdocs_docs | none | no | 12.100 |
| What's today's date? | get_time | get_time({"timezone": "UTC"}) | yes | 16.500 |
| What time is it in Cairo right now? | get_time | get_time({"timezone": "Africa/Cairo"}) | yes | 15.300 |
| How many days are left until the end of this year? | get_time | get_time({"timezone": "UTC"}) | yes | 32.400 |
| Give me the `copyright` line for my mkdocs.yml with the current year. | get_time, search_mkdocs_docs | get_time({"timezone": "UTC"}) | no | 14.900 |
| What year is it, and which mkdocs.yml setting adds a copyright notice? | get_time, search_mkdocs_docs | get_time({"timezone": "UTC"}), search_mkdocs_docs({"query": "copyright notice"}) | yes | 20.200 |
| Hi, what can you help me with? | none | none | yes | 24.300 |
| What is the capital of France? | none | none | yes | 6.000 |
| Thanks, that's all! | none | none | yes | 11.000 |