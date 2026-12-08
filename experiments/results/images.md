# Image retrieval experiment (bonus 1)

10 questions with a labelled screenshot, 11 questions that need none.

| Model | Hit@1 | MRR@10 | score of right image (mean) | best score, no-image questions (max) | gap (min right - max no-image) | best threshold | attach accuracy at best threshold | ms per query |
|---|---|---|---|---|---|---|---|---|
| CLIP ViT-B/32 (local) | 50% | 0.692 | 0.303 | 0.287 | -0.019 | 0.268 | 90% | 7 |
| gemini-embedding-2 (API) | 90% | 0.950 | 0.478 | 0.442 | -0.013 | 0.429 | 95% | 556 |


## CLIP ViT-B/32 (local)

| question | expected | rank | top1 | score |
|---|---|---|---|---|
| What does the dark mode of the mkdocs theme look like? | mkdocs_theme_dark_mode.png | 1 | mkdocs_theme_dark_mode.png | 0.323 |
| Show me the default mkdocs theme in light mode | mkdocs_theme_light_mode.png | 2 | color_mode_toggle_menu.png | 0.308 |
| Where is the menu to switch between light, dark and auto color mode? | color_mode_toggle_menu.png | 1 | color_mode_toggle_menu.png | 0.306 |
| How do I tick 'Add Python to PATH' in the Windows installer? | win-py-install.png | 1 | win-py-install.png | 0.359 |
| What does the readthedocs theme look like? | readthedocs.png | 2 | mkdocs_theme_light_mode.png | 0.281 |
| What does the search dialog with results look like? | search.png | 1 | search.png | 0.281 |
| What does a brand new MkDocs site look like in the browser? | screenshot.png | 3 | mkdocs_theme_light_mode.png | 0.346 |
| What files does a new project contain: mkdocs.yml and a docs folder? | initial-layout.png | 3 | screenshot.png | 0.337 |
| Show a site with several pages and Previous / Next buttons in the top bar | multipage.png | 4 | color_mode_toggle_menu.png | 0.277 |
| Where does the site name appear in the browser tab and header? | site-name.png | 1 | site-name.png | 0.278 |

## gemini-embedding-2 (API)

| question | expected | rank | top1 | score |
|---|---|---|---|---|
| What does the dark mode of the mkdocs theme look like? | mkdocs_theme_dark_mode.png | 1 | mkdocs_theme_dark_mode.png | 0.497 |
| Show me the default mkdocs theme in light mode | mkdocs_theme_light_mode.png | 2 | mkdocs_theme_dark_mode.png | 0.490 |
| Where is the menu to switch between light, dark and auto color mode? | color_mode_toggle_menu.png | 1 | color_mode_toggle_menu.png | 0.478 |
| How do I tick 'Add Python to PATH' in the Windows installer? | win-py-install.png | 1 | win-py-install.png | 0.518 |
| What does the readthedocs theme look like? | readthedocs.png | 1 | readthedocs.png | 0.483 |
| What does the search dialog with results look like? | search.png | 1 | search.png | 0.460 |
| What does a brand new MkDocs site look like in the browser? | screenshot.png | 1 | screenshot.png | 0.498 |
| What files does a new project contain: mkdocs.yml and a docs folder? | initial-layout.png | 1 | initial-layout.png | 0.493 |
| Show a site with several pages and Previous / Next buttons in the top bar | multipage.png | 1 | multipage.png | 0.438 |
| Where does the site name appear in the browser tab and header? | site-name.png | 1 | site-name.png | 0.429 |