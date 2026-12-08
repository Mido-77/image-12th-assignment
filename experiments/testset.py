"""The labelled test set used to compare design choices.

Each question comes with one or more "evidence" phrases: a sentence copied from the
MkDocs guide that answers it. A retrieved chunk counts as RELEVANT if it contains one
of the evidence phrases. Using text (not chunk ids) lets us judge ANY chunking method
the same way: fixed-size, heading-based, whole pages...

Most questions are written the way a user would ask, NOT with the words of the docs
("Where does the generated HTML go?" instead of "site_dir"), so the test checks
meaning-based search and not just keyword matching.
"""

QUESTIONS = [
    ("How do I add a page to the navigation?",
     ["format and layout of the global navigation", "defines which pages are included in the global site navigation"]),
    ("How can I host my documentation on GitHub for free?",
     ["you can easily use GitHub Pages to host the documentation"]),
    ("What command do I run to publish a project's docs to GitHub Pages?",
     ["Project Pages sites are simpler as the site files get deployed"]),
    ("I bought a domain name. How do I use it for my docs hosted on GitHub?",
     ["GitHub Pages includes support for using a Custom Domain"]),
    ("How do I set the copyright notice shown on my site?",
     ["Set the copyright information to be included"]),
    ("Where does the generated HTML go after I build the site?",
     ["The directory where the output HTML and other files are created"]),
    ("How can I change the folder that holds my Markdown source files?",
     ["The directory containing the documentation source markdown files"]),
    ("How do I make the default theme use dark colors?",
     ["Set the default color mode for the theme"]),
    ("How can readers switch between light and dark mode themselves?",
     ["Enable a toggle menu in the navigation bar"]),
    ("How do I add my own stylesheet to the site?",
     ["Set a list of CSS files", "to change the color of the headers in your documentation"]),
    ("Can I add custom JavaScript to every page?",
     ["Set a list of JavaScript files in your"]),
    ("How do I make the build stop when there is a warning?",
     ["to halt processing when a warning is raised"]),
    ("What address and port does the local preview server use?",
     ["Determines the address used when running"]),
    ("How do I keep some files out of the built site entirely?",
     ["to not be picked up into the built site"]),
    ("How can I have draft pages that show while I edit but are not published?",
     ["Draft files are available during"]),
    ("How do I turn on extra Markdown features such as admonitions?",
     ["Python Markdown supports a variety of extensions"]),
    ("Can a value in mkdocs.yml come from an environment variable?",
     ["the value of a configuration option may be set to the value of an environment variable"]),
    ("Several of my sites share the same settings. Can they use one common config file?",
     ["can be defined in a parent configuration file"]),
    ("How do I install MkDocs?",
     ["package using pip"]),
    ("What software do I need before I can install MkDocs?",
     ["MkDocs requires a recent version of Python"]),
    ("How do I link from one page of my docs to another page?",
     ["When linking between pages in the documentation"]),
    ("How do I include a picture in one of my pages?",
     ["you can also include other file types in your documentation"]),
    ("How can I put a title and other metadata at the top of a Markdown file?",
     ["YAML style meta-data consists of YAML key/value pairs",
      "MkDocs includes support for both YAML and MultiMarkdown style meta-data"]),
    ("How do I make a table in a page?",
     ["The tables extension adds a basic table syntax"]),
    ("How do I write a block of code without indenting it?",
     ["The fenced code blocks extension adds an alternate method"]),
    ("How do I replace just one part of the theme's HTML template?",
     ["implement many of their parts inside template blocks"]),
    ("How do I show the theme's interface in French?",
     ["set the locale parameter of the theme configuration option"]),
    ("How do I add an 'edit this page' link that points to my repository?",
     ["provides a link directly to the page in"]),
    ("Is there a free service other than GitHub that can host my docs?",
     ["Read the Docs offers free documentation hosting"]),
    ("How do I get a custom 'page not found' page?",
     ["include a 404.html file in the build directory"]),
    ("Can people open the docs from files on their computer, without a web server?",
     ["viewed in a browser using the"]),
    ("How do I change the language used by the built-in search?",
     ["A list of languages to use when building the search index"]),
    ("What should I name the file for my homepage?",
     ["the homepage in all of the examples above has been named"]),
    ("How can I run my own Python code during the build without making a plugin package?",
     ["A list of paths to Python scripts"]),
    ("MkDocs warns that some pages are not in the nav. How do I silence that on purpose?",
     ["intentionally exclude them from the nav, normally MkDocs warns about this"]),
    ("What is the required setting that gives my project its title?",
     ["This is a required setting, and should be a string that is used as the main title"]),
]

# Questions the docs CANNOT answer: used to see how high the "best" score is when
# nothing relevant exists (helps to judge thresholds).
OFF_TOPIC = [
    "What's today's date?",
    "Hi, what can you help me with?",
    "What is the capital of France?",
    "How do I bake a chocolate cake?",
    "How do I add a shopping cart to my website?",
]

# Bonus 1: which screenshot should come back for a question. Labelled by looking at the images.
IMAGE_QUESTIONS = [
    ("What does the dark mode of the mkdocs theme look like?", "mkdocs_theme_dark_mode.png"),
    ("Show me the default mkdocs theme in light mode", "mkdocs_theme_light_mode.png"),
    ("Where is the menu to switch between light, dark and auto color mode?", "color_mode_toggle_menu.png"),
    ("How do I tick 'Add Python to PATH' in the Windows installer?", "win-py-install.png"),
    ("What does the readthedocs theme look like?", "readthedocs.png"),
    ("What does the search dialog with results look like?", "search.png"),
    ("What does a brand new MkDocs site look like in the browser?", "screenshot.png"),
    ("What files does a new project contain: mkdocs.yml and a docs folder?", "initial-layout.png"),
    ("Show a site with several pages and Previous / Next buttons in the top bar", "multipage.png"),
    ("Where does the site name appear in the browser tab and header?", "site-name.png"),
]
