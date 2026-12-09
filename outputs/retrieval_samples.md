# Retrieval samples (deliverable 5)

Embedding model `gemini-embedding-001` + Chroma (cosine). For each question: the top chunks Chroma returned, and the best screenshot if its similarity passed the threshold.

The search is run on the raw question here. Inside the agent, the LLM writes its own search query (see agent_traces.md). For time-only and no-tool questions the agent does not search at all; they are shown to compare the scores.


## How do I add a page to the navigation?

*Docs only*

**1. `user-guide/writing-your-docs.md` > Writing your docs > File layout > Configure Pages and Navigation** (cosine similarity 0.736, part 1/2)

```text
[Writing your docs > File layout > Configure Pages and Navigation]
The nav configuration setting in your `mkdocs.yml` file
defines which pages are included in the global site navigation menu as well as
the structure of that menu. If not provided, the navigation will be
automatically created by discovering all the Markdown files in the
documentation directory. An automatically created
navigation configuration will always be sorted alphanumerically by file name
(except that index files will always be listed first within a sub-section). You
will need to manually define your navigation configuration if you would like
your navigation menu sorted differently.

A minimal navigation configuration could look like this:

'''yaml
nav:
  - index.md
  - about.md
'''

All paths in the navigation configuration must be relative to the `docs_dir`
configuration option. If that option is set to the default value, `docs`, the
source files for the above configuration would be located at `docs/index.md` and
`docs/about.md`.

The above example will result in two navigation items being created at the top
level and with their titles inferred from the contents of the Markdown file or,
if no title is defined within the file, of the file name. To override the title
in the `nav` setting add a title right before the filename.

'''yaml
nav:
  - Home: index.md
  - About: about.md
'''

Note that if a title is defined for a page in the navigation, that title will be
used throughout the site for that page and will override any title defined
within the page itself.

Navigation sub-sections can be created by listing related pages together under a
section title. For example:

'''yaml
nav:
  - Home: index.md
  - User Guide:
    - Writing your docs: writing-your-docs.md
    - Styling your docs: styling-your-docs.md
  - About:
    - License: license.md
    - Release Notes: release-notes.md
'''
```

**2. `user-guide/writing-your-docs.md` > Writing your docs > File layout > Configure Pages and Navigation** (cosine similarity 0.73, part 2/2)

```text
[Writing your docs > File layout > Configure Pages and Navigation]
'''yaml
nav:
  - Home: index.md
  - User Guide:
    - Writing your docs: writing-your-docs.md
    - Styling your docs: styling-your-docs.md
  - About:
    - License: license.md
    - Release Notes: release-notes.md
'''

With the above configuration we have three top level items: "Home", "User Guide"
and "About." "Home" is a link to the homepage for the site. Under the "User
Guide" section two pages are listed: "Writing your docs" and "Styling your
docs." Under the "About" section two more pages are listed: "License" and
"Release Notes."

Note that a section cannot have a page assigned to it. Sections are only
containers for child pages and sub-sections. You may nest sections as deeply as
you like. However, be careful that you don't make it too difficult for your
users to navigate through the site navigation by over-complicating the nesting.
While sections may mirror your directory structure, they do not have to.

Any pages not listed in your navigation configuration will still be rendered and
included with the built site, however, they will not be linked from the global
navigation and will not be included in the `previous` and `next` links. Such
pages will be "hidden" unless linked to directly.
```

**3. `user-guide/configuration.md` > Configuration > Documentation layout > nav** (cosine similarity 0.703, part 1/2)

```text
[Configuration > Documentation layout > nav]
This setting is used to determine the format and layout of the global navigation
for the site. A minimal navigation configuration could look like this:

'''yaml
nav:
  - 'index.md'
  - 'about.md'
'''

All paths in the navigation configuration must be relative to the
`docs_dir` configuration option. See the section on [configuring
pages and navigation] for a more detailed breakdown, including how to create
sub-sections.

Navigation items may also include links to external sites. While titles are
optional for internal links, they are required for external links. An external
link may be a full URL or a relative URL. Any path which is not found in the
files is assumed to be an external link. See the section about Meta-Data on
how MkDocs determines the page title of a document.

'''yaml
nav:
  - Introduction: 'index.md'
  - 'about.md'
  - 'Issue Tracker': 'https://example.com/'
'''

In the above example, the first two items point to local files while the third
points to an external site.

However, sometimes the MkDocs site is hosted in a subdirectory of a project's
site and you may want to link to other parts of the same site without including
the full domain. In that case, you may use an appropriate relative URL.

'''yaml
site_url: https://example.com/foo/

nav:
  - Home: '../'
  - 'User Guide': 'user-guide.md'
  - 'Bug Tracker': '/bugs/'
'''

In the above example, two different styles of external links are used. First,
note that the `site_url` indicates that the MkDocs site is hosted in the `/foo/`
subdirectory of the domain. Therefore, the `Home` navigation item is a relative
link that steps up one level to the server root and effectively points to
`https://example.com/`. The `Bug Tracker` item uses an absolute path from the
server root and effectively points to `https://example.com/bugs/`. Of course, the
`User Guide` points to a local MkDocs page.
```

**4. `user-guide/configuration.md` > Configuration > Documentation layout > nav** (cosine similarity 0.694, part 2/2)

```text
[Configuration > Documentation layout > nav]
In the above example, two different styles of external links are used. First,
note that the `site_url` indicates that the MkDocs site is hosted in the `/foo/`
subdirectory of the domain. Therefore, the `Home` navigation item is a relative
link that steps up one level to the server root and effectively points to
`https://example.com/`. The `Bug Tracker` item uses an absolute path from the
server root and effectively points to `https://example.com/bugs/`. Of course, the
`User Guide` points to a local MkDocs page.

default: By default `nav` will contain an alphanumerically sorted, nested
list of all the Markdown files found within the `docs_dir` and its
sub-directories. Index files will always be listed first within a sub-section.
```

Best screenshot: `img/multipage.png`, image similarity 0.413 (below threshold, not attached)


## How do I deploy my documentation to GitHub Pages?

*Docs only*

**1. `user-guide/deploying-your-docs.md` > Deploying your docs > GitHub Pages > Project Pages** (cosine similarity 0.788, part 1/1)

```text
[Deploying your docs > GitHub Pages > Project Pages]
Project Pages sites are simpler as the site files get deployed to a branch
within the project repository (`gh-pages` by default). After you `checkout` the
primary working branch (usually `master`) of the git repository where you
maintain the source documentation for your project, run the following command:

'''sh
mkdocs gh-deploy
'''

That's it! Behind the scenes, MkDocs will build your docs and use the
ghp-import tool to commit them to the `gh-pages` branch and push the
`gh-pages` branch to GitHub.

Use `mkdocs gh-deploy --help` to get a full list of options available for the
`gh-deploy` command.

Be aware that you will not be able to review the built site before it is pushed
to GitHub. Therefore, you may want to verify any changes you make to the docs
beforehand by using the `build` or `serve` commands and reviewing the built
files locally.

Warning:
You should never edit files in your pages repository by hand if you're using
the `gh-deploy` command because you will lose your work the next time you
run the command.

Warning:
If there are untracked files or uncommitted work in the local repository where
`mkdocs gh-deploy` is run, these will be included in the pages that are deployed.
```

**2. `user-guide/deploying-your-docs.md` > Deploying your docs > GitHub Pages** (cosine similarity 0.783, part 1/1)

```text
[Deploying your docs > GitHub Pages]
A basic guide to deploying your docs to various hosting providers

If you host the source code for a project on GitHub, you can easily use
GitHub Pages to host the documentation for your project. There are two basic

Pages sites. They are nearly identical but have some important differences,
which require a different work flow when deploying.
```

**3. `user-guide/deploying-your-docs.md` > Deploying your docs > GitHub Pages > Organization and User Pages** (cosine similarity 0.763, part 1/1)

```text
[Deploying your docs > GitHub Pages > Organization and User Pages]
User and Organization Pages sites are not tied to a specific project, and the
site files are deployed to the `master` branch in a dedicated repository named
with the GitHub account name. Therefore, you need working copies of two
repositories on our local system. For example, consider the following file
structure:

'''text
my-project/
    mkdocs.yml
    docs/
orgname.github.io/
'''

After making and verifying updates to your project you need to change
directories to the `orgname.github.io` repository and call the
`mkdocs gh-deploy` command from there:

'''sh
cd ../orgname.github.io/
mkdocs gh-deploy --config-file ../my-project/mkdocs.yml --remote-branch master
'''

Note that you need to explicitly point to the `mkdocs.yml` configuration file as
it is no longer in the current working directory. You also need to inform the
deploy script to commit to the `master` branch. You may override the default
with the remote_branch configuration setting, but if you forget to change
directories before running the deploy script, it will commit to the `master`
branch of your project, which you probably don't want.
```

**4. `user-guide/deploying-your-docs.md` > Deploying your docs > GitHub Pages > Custom Domains** (cosine similarity 0.745, part 1/1)

```text
[Deploying your docs > GitHub Pages > Custom Domains]
GitHub Pages includes support for using a Custom Domain for your site. In
addition to the steps documented by GitHub, you need to take one additional step
so that MkDocs will work with your custom domain. You need to add a `CNAME` file
to the root of your docs_dir. The file must contain a single bare domain or
subdomain on a single line (see MkDocs' own CNAME file as an example). You may
create the file manually, or use GitHub's web interface to set up the custom
domain (under Settings / Custom Domain). If you use the web interface, GitHub
will create the `CNAME` file for you and save it to the root of your "pages"
branch. So that the file does not get removed the next time you deploy, you need
to copy the file to your `docs_dir`. With the file properly included in your
`docs_dir`, MkDocs will include the file in your built site and push it to your
"pages" branch each time you run the `gh-deploy` command.

If you are having problems getting a custom domain to work, see GitHub's
documentation on Troubleshooting custom domains.
```

Best screenshot: `img/readthedocs.png`, image similarity 0.443 (attached)


## How do I switch the mkdocs theme to dark mode?

*Docs + screenshot (bonus)*

**1. `user-guide/choosing-your-theme.md` > Choosing your Theme > mkdocs** (cosine similarity 0.772, part 1/2)

```text
[Choosing your Theme > mkdocs]
The default theme, which was built as a custom Bootstrap theme, supports almost
every feature of MkDocs.

(screenshot: MkDocs theme in light mode)

(screenshot: MkDocs theme in dark mode)

In addition to the default theme configuration options, the `mkdocs` theme
supports the following options:

*   `color_mode`: Set the default color mode for the theme to one of `light`,
    `dark`, or `auto`. The `auto` mode will switch to `light` or `dark` based on
    the system configuration of the user's device. Default: `light`.

*   `user_color_mode_toggle`: Enable a toggle menu in the navigation bar
    which allows users to select their preferred `color_mode` (light, dark, auto)
    from within the browser and save their preference for future page loads. The
    default selection of the toggle menu on first page load is the value set to
    `color_mode`. Default: `false`.

(screenshot: color mode toggle menu)

*   `nav_style`: Adjust the visual style of the top navigation bar. Set to
    one of `primary`, `dark` or `light`. Default: `primary`. This option is
    independent of the `color_mode` option and must be defined separately.

*   `highlightjs`: Enables highlighting of source code in code blocks using
    the highlight.js JavaScript library. Default: `True`.

*   `hljs_style`: The highlight.js library provides many different styles
    (color variations) for highlighting source code in code blocks. Set this to
    the name of the desired style when in `light` mode. Default: `github`.

*   `hljs_style_dark`: Set this to the name of the desired highlight.js
    style when in `dark` mode. Default: `github_dark`.

*   `hljs_languages`: By default, highlight.js only supports 23 common
    languages. List additional languages here to include support for them.

    '''yaml
    theme:
      name: mkdocs
      highlightjs: true
      hljs_languages:
        - yaml
        - rust
    '''
```

**2. `user-guide/choosing-your-theme.md` > Choosing your Theme** (cosine similarity 0.73, part 1/1)

```text
[Choosing your Theme]
Selecting and configuring a theme.

MkDocs includes two built-in themes (mkdocs and
readthedocs), as documented below. However, many [third party
themes] are available to choose from as well.

To choose a theme, set the theme configuration option in your `mkdocs.yml`
config file.

'''yaml
theme:
  name: readthedocs
'''
```

**3. `user-guide/choosing-your-theme.md` > Choosing your Theme > mkdocs** (cosine similarity 0.713, part 2/2)

```text
[Choosing your Theme > mkdocs]
    '''yaml
    theme:
      name: mkdocs
      highlightjs: true
      hljs_languages:
        - yaml
        - rust
    '''

*   `analytics`: Defines configuration options for an analytics service.
    Currently, only Google Analytics v4 is supported via the `gtag` option.

    *   `gtag`: To enable Google Analytics, set to a Google Analytics v4
    tracking ID, which uses the `G-` format. See Google's documentation to
    Set up Analytics for a website and/or app (GA4) or to
    Upgrade to a Google Analytics 4 property.

        '''yaml
        theme:
          name: mkdocs
          analytics:
            gtag: G-ABC123
        '''

        When set to the default (`null`) Google Analytics is disabled for the
        site.

*   `shortcuts`: Defines keyboard shortcut keys.

    '''yaml
    theme:
      name: mkdocs
      shortcuts:
        help: 191    # ?
        next: 78     # n
        previous: 80 # p
        search: 83   # s
    '''

    All values must be numeric key codes. It is best to use keys that are
    available on all keyboards. You may use https://keycode.info/ to determine
    the key code for a given key.

    *   `help`: Display a help modal that lists the keyboard shortcuts.
        Default: `191` (&quest;)

    *   `next`: Navigate to the "next" page. Default: `78` (n)

    *   `previous`: Navigate to the "previous" page. Default: `80` (p)

    *   `search`: Display the search modal. Default: `83` (s)

*   `navigation_depth`: The maximum depth of the navigation tree in the
    sidebar. Default: `2`.

*   `locale`: The locale (language/location) used to
    build the theme. If your locale is not yet supported, it will fall back
    to the default.

    The following locales are supported by this theme:

    * `en`: English (default)
    * (see the list of existing directories `mkdocs/themes/mkdocs/locales/*/`)

    See the guide on localizing your theme for more information.
```

**4. `user-guide/customizing-your-theme.md` > Customizing Your Theme > Using the docs_dir** (cosine similarity 0.693, part 1/1)

```text
[Customizing Your Theme > Using the docs_dir]
The extra_css and extra_javascript configuration options can be used to
make tweaks and customizations to existing themes. To use these, you simply
need to include either CSS or JavaScript files within your [documentation
directory].

For example, to change the color of the headers in your documentation, create
a file called (for example) `style.css` and place it next to the documentation Markdown. In
that file add the following CSS.

'''css
h1 {
  color: red;
}
'''

Then you need to add it to `mkdocs.yml`:

'''yaml
extra_css:
  - style.css
'''

After making these changes, they should be visible when you run
`mkdocs serve` - if you already had this running, you should see that the CSS
changes were automatically picked up and the documentation will be updated.

Note:
Any extra CSS or JavaScript files will be added to the generated HTML
document after the page content. If you desire to include a JavaScript
library, you may have better success including the library by using the
theme custom_dir.
```

Best screenshot: `img/color_mode_toggle_menu.png`, image similarity 0.518 (attached)


## What's today's date?

*Time only*

**1. `user-guide/installation.md` > MkDocs Installation > Requirements** (cosine similarity 0.577, part 1/1)

```text
[MkDocs Installation > Requirements]
A detailed guide.

MkDocs requires a recent version of Python and the Python package
manager, pip, to be installed on your system.

You can check if you already have these installed from the command line:

'''console
$ python --version
Python 3.8.2
$ pip --version
pip 20.0.2 from /usr/local/lib/python3.8/site-packages/pip (python 3.8)
'''

If you already have those packages installed, you may skip down to Installing
MkDocs.
```

**2. `user-guide/README.md` > User Guide** (cosine similarity 0.572, part 1/1)

```text
[User Guide]
Building Documentation with MkDocs

The MkDocs User Guide provides documentation for users of MkDocs. See
Getting Started for an introductory tutorial. You can jump directly to a
page listed below, or use the *next* and *previous* buttons in the navigation
bar at the top of the page to move through the documentation in order.

- Installation
- Writing Your Docs
- Choosing Your Theme
- Customizing Your Theme
- Localizing Your Theme
- Configuration
- Command Line Interface
- Deploying Your Docs
```

**3. `user-guide/localizing-your-theme.md` > Localizing Your Theme > Supported locales** (cosine similarity 0.567, part 1/1)

```text
[Localizing Your Theme > Supported locales]
In most cases a locale is designated by the ISO-639-1 (2-letter) abbreviation
for your language. However, a locale may also include a territory (or region or
county) code as well. The language and territory must be separated by an
underscore. For example, some possible locales for English might include `en`,
`en_AU`, `en_GB`, and `en_US`.

For a list of locales supported by the theme you are using, see that theme's
documentation.

- mkdocs
- readthedocs

Warning:
If you configure a language locale which is not yet supported by the theme
that you are using, MkDocs will fall back to the theme's default locale.
```

**4. `user-guide/writing-your-docs.md` > Writing your docs > Writing with Markdown > Meta-Data > YAML Style Meta-Data** (cosine similarity 0.559, part 1/1)

```text
[Writing your docs > Writing with Markdown > Meta-Data > YAML Style Meta-Data]
YAML style meta-data consists of YAML key/value pairs wrapped in YAML style
delimiters to mark the start and/or end of the meta-data. The first line of
a document must be `---`. The meta-data ends at the first line containing an
end deliminator (either `---` or `...`). The content between the delimiters is
parsed as YAML.

'''text
---
title: My Document
summary: A brief description of my document.
authors:
    - Waylan Limberg
    - Tom Christie
date: 2018-07-10
some_url: https://example.com
---
This is the first paragraph of the document.
'''

YAML is able to detect data types. Therefore, in the above example, the values
of `title`, `summary` and `some_url` are strings, the value of `authors` is a
list of strings and the value of `date` is a `datetime.date` object. Note that
the YAML keys are case sensitive and MkDocs expects keys to be all lowercase.
The top level of the YAML must be a collection of key/value pairs, which results
in a Python `dict` being returned. If any other type is returned or the YAML
parser encounters an error, then MkDocs does not recognize the section as
meta-data, the page's `meta` attribute will be empty, and the section is not
removed from the document.
```

Best screenshot: `img/site-name.png`, image similarity 0.319 (below threshold, not attached)


## Give me the `copyright` line for my mkdocs.yml with the current year.

*Both tools*

**1. `user-guide/configuration.md` > Configuration > Project information > copyright** (cosine similarity 0.736, part 1/1)

```text
[Configuration > Project information > copyright]
Set the copyright information to be included in the documentation by the theme.

default: `null`
```

**2. `user-guide/choosing-your-theme.md` > Choosing your Theme > mkdocs** (cosine similarity 0.694, part 2/2)

```text
[Choosing your Theme > mkdocs]
    '''yaml
    theme:
      name: mkdocs
      highlightjs: true
      hljs_languages:
        - yaml
        - rust
    '''

*   `analytics`: Defines configuration options for an analytics service.
    Currently, only Google Analytics v4 is supported via the `gtag` option.

    *   `gtag`: To enable Google Analytics, set to a Google Analytics v4
    tracking ID, which uses the `G-` format. See Google's documentation to
    Set up Analytics for a website and/or app (GA4) or to
    Upgrade to a Google Analytics 4 property.

        '''yaml
        theme:
          name: mkdocs
          analytics:
            gtag: G-ABC123
        '''

        When set to the default (`null`) Google Analytics is disabled for the
        site.

*   `shortcuts`: Defines keyboard shortcut keys.

    '''yaml
    theme:
      name: mkdocs
      shortcuts:
        help: 191    # ?
        next: 78     # n
        previous: 80 # p
        search: 83   # s
    '''

    All values must be numeric key codes. It is best to use keys that are
    available on all keyboards. You may use https://keycode.info/ to determine
    the key code for a given key.

    *   `help`: Display a help modal that lists the keyboard shortcuts.
        Default: `191` (&quest;)

    *   `next`: Navigate to the "next" page. Default: `78` (n)

    *   `previous`: Navigate to the "previous" page. Default: `80` (p)

    *   `search`: Display the search modal. Default: `83` (s)

*   `navigation_depth`: The maximum depth of the navigation tree in the
    sidebar. Default: `2`.

*   `locale`: The locale (language/location) used to
    build the theme. If your locale is not yet supported, it will fall back
    to the default.

    The following locales are supported by this theme:

    * `en`: English (default)
    * (see the list of existing directories `mkdocs/themes/mkdocs/locales/*/`)

    See the guide on localizing your theme for more information.
```

**3. `user-guide/configuration.md` > Configuration > Special YAML tags > Paths relative to the current file or site** (cosine similarity 0.685, part 1/1)

```text
[Configuration > Special YAML tags > Paths relative to the current file or site]
New: New in version 1.5.

Some Markdown extensions can benefit from knowing the path of the Markdown file that's currently being processed, or just the root path of the current site. For that, the special tag `!relative` can be used in most contexts within the config file, though the only known usecases are within `markdown_extensions`.

Examples of the possible values are:

'''yaml
- !relative  # Relative to the directory of the current Markdown file
- !relative $docs_dir  # Path of the docs_dir
- !relative $config_dir  # Path of the directory that contains the main mkdocs.yml
- !relative $config_dir/some/child/dir  # Some subdirectory of the root config directory
'''

(Here, `$docs_dir` and `$config_dir` are currently the *only* special prefixes that are recognized.)

Example:

'''yaml
markdown_extensions:
  - pymdownx.snippets:
      base_path: !relative  # Relative to the current Markdown file
'''

This allows the pymdownx.snippets extension to include files relative to the current Markdown file, which without this tag it would have no way of knowing.

Note: Even for the default case, any extension's base path is technically the *current working directory* although the assumption is that it's the *directory of mkdocs.yml*. So even if you don't want the paths to be relative, to improve the default behavior, always prefer to use this idiom:

'''yaml
markdown_extensions:
  - pymdownx.snippets:
      base_path: !relative $config_dir  # Relative to the root directory with mkdocs.yml
'''
```

**4. `user-guide/installation.md` > MkDocs Installation > Installing MkDocs** (cosine similarity 0.682, part 1/1)

```text
[MkDocs Installation > Installing MkDocs]
Install the `mkdocs` package using pip:

'''bash
pip install mkdocs
'''

You should now have the `mkdocs` command installed on your system. Run `mkdocs
--version` to check that everything worked okay.

'''console
$ mkdocs --version
mkdocs, version 1.2.0 from /usr/local/lib/python3.8/site-packages/mkdocs (Python 3.8)
'''

Note:
If you would like manpages installed for MkDocs, the click-man tool can
generate and install them for you. Simply run the following two commands:

'''bash
pip install click-man
click-man --target path/to/man/pages mkdocs
'''

See the click-man documentation for an explanation of why manpages are
not automatically generated and installed by pip.
<!-- -->
Note:
If you are using Windows, some of the above commands may not work
out-of-the-box.

A quick solution may be to preface every Python command with `python -m`
like this:

'''bash
python -m pip install mkdocs
python -m mkdocs
'''

For a more permanent solution, you may need to edit your `PATH` environment
variable to include the `Scripts` directory of your Python installation.
Recent versions of Python include a script to do this for you. Navigate to
your Python installation directory (for example `C:\Python38\`), open the
`Tools`, then `Scripts` folder, and run the `win_add2path.py` file by double
clicking on it. Alternatively, you can download the script and run it
(`python win_add2path.py`).
```

Best screenshot: `img/mkdocs_theme_dark_mode.png`, image similarity 0.396 (below threshold, not attached)


## Hi, what can you help me with?

*No tool*

**1. `user-guide/README.md` > User Guide** (cosine similarity 0.638, part 1/1)

```text
[User Guide]
Building Documentation with MkDocs

The MkDocs User Guide provides documentation for users of MkDocs. See
Getting Started for an introductory tutorial. You can jump directly to a
page listed below, or use the *next* and *previous* buttons in the navigation
bar at the top of the page to move through the documentation in order.

- Installation
- Writing Your Docs
- Choosing Your Theme
- Customizing Your Theme
- Localizing Your Theme
- Configuration
- Command Line Interface
- Deploying Your Docs
```

**2. `user-guide/configuration.md` > Configuration > Documentation layout > validation** (cosine similarity 0.625, part 2/2)

```text
[Configuration > Documentation layout > validation]
Full list of values and examples of log messages that they can hide or make more prominent:

*   `validation.nav.omitted_files`
    * > The following pages exist in the docs directory, but are not included in the "nav" configuration: ...
*   `validation.nav.not_found`
    * > A reference to 'foo/bar.md' is included in the 'nav' configuration, which is not found in the documentation files.
    * > A reference to 'foo/bar.md' is included in the 'nav' configuration, but this file is excluded from the built site.
*   `validation.nav.absolute_links`
    * > An absolute path to '/foo/bar.html' is included in the 'nav' configuration, which presumably points to an external resource.
<!-- -->
*   `validation.links.not_found`
    * > Doc file 'example.md' contains a link '../foo/bar.md', but the target is not found among documentation files.
    * > Doc file 'example.md' contains a link to 'foo/bar.md' which is excluded from the built site.
*   `validation.links.anchors`
    * > Doc file 'example.md' contains a link '../foo/bar.md#some-heading', but the doc 'foo/bar.md' does not contain an anchor '#some-heading'.
    * > Doc file 'example.md' contains a link '#some-heading', but there is no such anchor on this page.
*   `validation.links.absolute_links`
    * > Doc file 'example.md' contains an absolute link '/foo/bar.html', it was left as is. Did you mean 'foo/bar.md'?
*   `validation.links.unrecognized_links`
    * > Doc file 'example.md' contains an unrecognized relative link '../foo/bar/', it was left as is. Did you mean 'foo/bar.md'?
    * > Doc file 'example.md' contains an unrecognized relative link 'mail\@example.com', it was left as is. Did you mean 'mailto:mail\@example.com'?
```

**3. `user-guide/installation.md` > MkDocs Installation > Requirements** (cosine similarity 0.619, part 1/1)

```text
[MkDocs Installation > Requirements]
A detailed guide.

MkDocs requires a recent version of Python and the Python package
manager, pip, to be installed on your system.

You can check if you already have these installed from the command line:

'''console
$ python --version
Python 3.8.2
$ pip --version
pip 20.0.2 from /usr/local/lib/python3.8/site-packages/pip (python 3.8)
'''

If you already have those packages installed, you may skip down to Installing
MkDocs.
```

**4. `user-guide/choosing-your-theme.md` > Choosing your Theme > mkdocs** (cosine similarity 0.615, part 1/2)

```text
[Choosing your Theme > mkdocs]
The default theme, which was built as a custom Bootstrap theme, supports almost
every feature of MkDocs.

(screenshot: MkDocs theme in light mode)

(screenshot: MkDocs theme in dark mode)

In addition to the default theme configuration options, the `mkdocs` theme
supports the following options:

*   `color_mode`: Set the default color mode for the theme to one of `light`,
    `dark`, or `auto`. The `auto` mode will switch to `light` or `dark` based on
    the system configuration of the user's device. Default: `light`.

*   `user_color_mode_toggle`: Enable a toggle menu in the navigation bar
    which allows users to select their preferred `color_mode` (light, dark, auto)
    from within the browser and save their preference for future page loads. The
    default selection of the toggle menu on first page load is the value set to
    `color_mode`. Default: `false`.

(screenshot: color mode toggle menu)

*   `nav_style`: Adjust the visual style of the top navigation bar. Set to
    one of `primary`, `dark` or `light`. Default: `primary`. This option is
    independent of the `color_mode` option and must be defined separately.

*   `highlightjs`: Enables highlighting of source code in code blocks using
    the highlight.js JavaScript library. Default: `True`.

*   `hljs_style`: The highlight.js library provides many different styles
    (color variations) for highlighting source code in code blocks. Set this to
    the name of the desired style when in `light` mode. Default: `github`.

*   `hljs_style_dark`: Set this to the name of the desired highlight.js
    style when in `dark` mode. Default: `github_dark`.

*   `hljs_languages`: By default, highlight.js only supports 23 common
    languages. List additional languages here to include support for them.

    '''yaml
    theme:
      name: mkdocs
      highlightjs: true
      hljs_languages:
        - yaml
        - rust
    '''
```

Best screenshot: `img/search.png`, image similarity 0.338 (below threshold, not attached)


## How do I add a shopping cart to my MkDocs site?

*Not in the docs*

**1. `user-guide/README.md` > User Guide** (cosine similarity 0.697, part 1/1)

```text
[User Guide]
Building Documentation with MkDocs

The MkDocs User Guide provides documentation for users of MkDocs. See
Getting Started for an introductory tutorial. You can jump directly to a
page listed below, or use the *next* and *previous* buttons in the navigation
bar at the top of the page to move through the documentation in order.

- Installation
- Writing Your Docs
- Choosing Your Theme
- Customizing Your Theme
- Localizing Your Theme
- Configuration
- Command Line Interface
- Deploying Your Docs
```

**2. `user-guide/deploying-your-docs.md` > Deploying your docs > Read the Docs** (cosine similarity 0.682, part 1/1)

```text
[Deploying your docs > Read the Docs]
Read the Docs offers free documentation hosting. You can import your docs
using the Git version control system. Read the Docs supports MkDocs out-of-the-box.
Follow the instructions on their site to arrange the files in your repository properly,
create an account and point it at your publicly hosted repository. If properly
configured, your documentation will update each time you push commits to your
public repository.
```

**3. `user-guide/choosing-your-theme.md` > Choosing your Theme** (cosine similarity 0.677, part 1/1)

```text
[Choosing your Theme]
Selecting and configuring a theme.

MkDocs includes two built-in themes (mkdocs and
readthedocs), as documented below. However, many [third party
themes] are available to choose from as well.

To choose a theme, set the theme configuration option in your `mkdocs.yml`
config file.

'''yaml
theme:
  name: readthedocs
'''
```

**4. `user-guide/deploying-your-docs.md` > Deploying your docs > Other Providers** (cosine similarity 0.674, part 1/1)

```text
[Deploying your docs > Other Providers]
Any hosting provider which can serve static files can be used to serve
documentation generated by MkDocs. While it would be impossible to document how
to upload the docs to every hosting provider out there, the following guidelines
should provide some general assistance.

When you build your site (using the `mkdocs build` command), all of the files
are written to the directory assigned to the site_dir configuration option
(defaults to `"site"`) in your `mkdocs.yaml` config file. Generally, you will
simply need to copy the contents of that directory to the root directory of your
hosting provider's server. Depending on your hosting provider's setup, you may
need to use a graphical or command line ftp, ssh or scp client to transfer
the files.

For example, a typical set of commands from the command line might look
something like this:

'''sh
mkdocs build
scp -r ./site user@host:/path/to/server/root
'''

Of course, you will need to replace `user` with the username you have with your
hosting provider and `host` with the appropriate domain name. Additionally, you
will need to adjust the `/path/to/server/root` to match the configuration of
your hosts' file system.

See your host's documentation for specifics. You will likely want to search
their documentation for "ftp" or "uploading site".
```

Best screenshot: `img/readthedocs.png`, image similarity 0.452 (attached)
