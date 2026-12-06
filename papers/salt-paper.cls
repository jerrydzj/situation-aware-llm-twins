% The design of this repository's papers. A paper loads it with \documentclass{salt-paper} and holds only content, so
% changing the look, or moving to a venue's template, means changing this file and not the paper.
\NeedsTeXFormat{LaTeX2e}
\ProvidesClass{salt-paper}[2026/11/23 Situation-aware LLM twins paper design]
\LoadClass[11pt]{article}

% Two anchors set the design. The page width sets the frame: the text width is the page width over the golden ratio,
% and every width inside it (figures, the abstract, the footnote rule) is a golden-ratio proportion of the text width.
% The 10pt text of tables and figures sets the ladder: every gap, vertical or horizontal, is 10pt times a power of
% 1.272, the square root of the golden ratio: 0.71, 1.15, 1.46, 1.86, 2.36, 3.00, 3.82, 4.86, 6.18, 7.86, 10, 12.72,
% 16.18, 20.58. Rule weights step by the golden ratio: 0.31, 0.5, 0.81. Font sizes and line spacing are LaTeX's own,
% and every vertical gap is added on top of the normal line spacing. salt.mplstyle sets figures on the same ladder.
%
% Vertical levels, from the outside in. Every element declares a space before it, and a heading a minimum space below
% it; where two spaces meet, the larger wins (LaTeX's \addvspace), and space at the top of a page is dropped. Units
% nest, and a unit's internal breaks sit one level below its own, so the levels follow the nesting: a major unit holds
% sections, a section subsections, a subsection blocks, a block inner breaks. Below the block level, levels step by the
% golden ratio rather than its square root, since gaps of a few points one root step apart look the same.
%   20.58 major       title, byline, abstract and body from one another; text to a table or figure; the content
%                     area to the top of the page number's line (the frame)
%   16.18 section     above a section heading; a break inside a major unit: between two tables or figures
%   12.72 subsection  above a subsection heading
%   10    block       above a headed block (\paragraph); below every heading, as a minimum; caption to its table or
%                     figure; "Abstract" to its text; around a list, a displayed equation or the example prompt; text
%                     to the footnote rule
%    6.18 inner       a break inside a block: the footnote rule to the first note, between the prompt's messages; and
%                     the reduced gap around an equation that follows a short line
%    4.86 item        list items; around a nested list; bibliography entries; author to date; the prompt's message
%                     label to its text
%    3.00 fine        paragraphs within a prompt message, which have no indent
%    0    paragraph   between paragraphs, between footnotes, and between paragraphs within a list item
% Tables space their rows as a component, beside the levels: 1.86 from a row to the rule below it, 3.00 from a rule
% to the row below it, 4.86 between groups of rows. LaTeX's manual skips are aliases: \smallskip 3.00, \medskip 6.18,
% \bigskip 12.72. A gap of 10 or more may stretch or shrink by the gap over the golden ratio to the fourth (about 15%,
% eight steps down the ladder), so LaTeX can fit pages; a smaller gap is fixed.
%
% Horizontal tokens, by role:
%   16.18 indent  structure: a paragraph's first line, the text of every list level, the hanging indent of footnotes
%                 and bibliography entries, and the example prompt's inset; a later paragraph inside a list item or a
%                 footnote starts one more indent in
%   10    gap     a heading or column from its neighbor: between table or array columns, a section or subsection
%                 number from its title, a run-in heading from its text
%    4.86 label   a label from what it marks: list labels, footnote marks, caption labels, figure axis labels, and a
%                 legend's line from its text (salt.mplstyle)
% Inside a figure's axes, ticks are 3.82 long and 3.82 from their labels, in both directions.

% Fonts: Latin Modern, the Computer Modern of LaTeX's default look, with microtype's character protrusion and font
% expansion. inputs.py typesets the figures' text in the same fonts.
\RequirePackage[T1]{fontenc}
\RequirePackage{lmodern}
\RequirePackage[protrusion=true,expansion=true]{microtype}
\frenchspacing

% PDF text: the PDF holds a real space between words and a Unicode mapping for every glyph, so copied, searched and
% extracted text reads as typed (pdfTeX otherwise only positions the words, and readers guess the spaces). Neither
% changes what the page shows.
\input{glyphtounicode}
\pdfgentounicode=1
\pdfinterwordspaceon

% Page: US letter. The text width is the page width over the golden ratio, 379.66pt (5.25in, about 77 characters a
% line), and the margin m, (page width - text width)/2 = 117.32pt, is the same on all four sides of what is visible:
% beside the text, above its first line and below the page number. The page number's line starts 20.58pt below the
% content area, so its baseline sits 30.10pt below it (20.58 plus the 9.52pt height of a line's strut), and the text
% height, 530.18pt, takes the rest. It is not rounded to whole lines: the space left under the last line stays at the
% bottom of the text, which is ragged anyway. The top margin, 114.95pt, and the text height were set so that the first
% line's top and the page number's bottom measure m from the page's edges in the PDF. salt.mplstyle sizes figures to
% this text width.
\RequirePackage[letterpaper,textwidth=379.66pt,top=114.95pt,textheight=530.18pt,footskip=30.10pt]{geometry}
\clubpenalty=10000
\widowpenalty=10000
\displaywidowpenalty=10000

% Paragraphs: the indent marks a new paragraph, with no space between paragraphs
\setlength\parindent{16.18pt}
\setlength\parskip{0pt}

% Manual skips
\setlength\smallskipamount{3.00pt}
\setlength\medskipamount{6.18pt}
\setlength\bigskipamount{12.72pt plus 1.86pt minus 1.86pt}
\setlength\fboxsep{3.00pt}

% Lists: every level indents by the one indent, with 4.86pt from a label to its text, and a later paragraph inside an
% item starts one more indent in, since nothing else marks it. A list is set off as a block
% (10pt), and items at every level, and a nested list, are 4.86pt apart.
\setlength\leftmargini{16.18pt}
\setlength\leftmarginii{16.18pt}
\setlength\leftmarginiii{16.18pt}
\setlength\leftmarginiv{16.18pt}
\setlength\leftmarginv{16.18pt}
\setlength\leftmarginvi{16.18pt}
\setlength\labelsep{4.86pt}
\setlength\partopsep{0pt}
\def\@listI{\leftmargin\leftmargini \listparindent 16.18\p@ \parsep\z@ \partopsep\z@
  \topsep 10\p@ \@plus 1.46\p@ \@minus 1.46\p@ \itemsep 4.86\p@}
\def\@listii{\leftmargin\leftmarginii \listparindent 16.18\p@
  \labelwidth\leftmarginii \advance\labelwidth-\labelsep \parsep\z@ \partopsep\z@
  \topsep 4.86\p@ \itemsep 4.86\p@}
\def\@listiii{\leftmargin\leftmarginiii \listparindent 16.18\p@
  \labelwidth\leftmarginiii \advance\labelwidth-\labelsep \parsep\z@ \partopsep\z@
  \topsep 4.86\p@ \itemsep 4.86\p@}

% Displayed equations: set off by 10pt, or by 6.18pt when the line before is short. LaTeX resets
% these and the first list level with every change of font size, so the settings are added to each size the paper uses.
\def\salt@spacing{%
  \abovedisplayskip 10\p@ \@plus 1.46\p@ \@minus 1.46\p@
  \belowdisplayskip \abovedisplayskip
  \abovedisplayshortskip 6.18\p@
  \belowdisplayshortskip 6.18\p@
  \let\@listi\@listI}
\@for\salt@size:=normalsize,small,footnotesize\do{%
  \expandafter\g@addto@macro\csname\salt@size\space\endcsname{\salt@spacing}}
\normalsize

% Footnotes: a 0.5pt rule, as long as the text width over the golden ratio squared. The rule sits 10pt below where
% the next line of text would start, taking the last line to end at the depth of a 'p' (2.13pt below its baseline,
% against the 4.08pt of a line's strut), and the first note starts 6.18pt below the rule; notes follow one another
% with no extra space. The rule takes no net space, as LaTeX requires, so the skip carries both gaps. Every line of a
% note hangs at the one indent, with the mark 4.86pt before it, as a list's label; a later paragraph starts one more
% indent in.
\setlength\footnotesep{7.7pt}           % LaTeX's own: the strut of a footnote line
\setlength{\skip\footins}{18.63pt plus 1.46pt minus 1.46pt}   % 10 + 4.08 - 2.13 to the rule, + 0.5 + 6.18 to the note
\renewcommand\footnoterule{\kern-6.68\p@ \hrule \@height 0.5\p@ \@width 0.381966\columnwidth \kern 6.18\p@}
\renewcommand\@makefntext[1]{%
  \leftskip 16.18\p@ \parindent 16.18\p@ \noindent \llap{\@textsuperscript{\normalfont\@thefnmark}\hskip 4.86\p@}#1}

% Title block: the title, then the byline (the author and the version line, siblings in body type), each a top-level
% part 20.58pt from the next. The version line, \saltversion, is the release's date, or the date and commit of a
% draft, which papers/render writes to build/version.tex.
\InputIfFileExists{build/version.tex}{}{\newcommand\saltversion{Draft}}
\renewcommand\@maketitle{%
  {\centering
    {\LARGE\bfseries\@title\par}
    \vskip 20.58pt plus 3.00pt minus 3.00pt
    {\normalsize\@author\par}
    \vskip 4.86pt
    {\normalsize\saltversion\par}}
  \vskip 20.58pt plus 3.00pt minus 3.00pt}

% LaTeX's \maketitle sets the title's footnotes (\thanks) in its own layout; this version keeps the layout above and
% only marks them with symbols, as LaTeX does.
\renewcommand\maketitle{\par
  \begingroup
    \renewcommand\thefootnote{\@fnsymbol\c@footnote}%
    \def\@makefnmark{\rlap{\@textsuperscript{\normalfont\@thefnmark}}}%
    \newpage \global\@topnum\z@ \@maketitle \thispagestyle{plain}\@thanks
  \endgroup
  \setcounter{footnote}{0}%
  \global\let\thanks\relax \global\let\maketitle\relax \global\let\@maketitle\relax \global\let\@thanks\@empty
  \global\let\@author\@empty \global\let\@date\@empty \global\let\@title\@empty
  \global\let\title\relax \global\let\author\relax \global\let\date\relax \global\let\and\relax}

% Abstract: as wide as the text width over the square root of the golden ratio and centered, with its heading 10pt
% above its text and 20.58pt to what follows. One paragraph, so no indent.
\renewenvironment{abstract}{%
  \par\small
  {\centering\bfseries\abstractname\par}
  \vskip 10pt plus 1.46pt minus 1.46pt
  \leftskip\dimexpr(\textwidth-\textwidth*1000/1272)/2\relax \rightskip\leftskip \noindent\ignorespaces}
  {\par\addvspace{20.58pt plus 3.00pt minus 3.00pt}}

% Headings
\RequirePackage{titlesec}
\titleformat{\section}{\large\bfseries}{\thesection}{10pt}{}
\titleformat{\subsection}{\normalsize\bfseries}{\thesubsection}{10pt}{}
\titlespacing*{\section}{0pt}{16.18pt plus 2.36pt minus 2.36pt}{10pt plus 1.46pt minus 1.46pt}
\titlespacing*{\subsection}{0pt}{12.72pt plus 1.86pt minus 1.86pt}{10pt plus 1.46pt minus 1.46pt}
\titleformat{\paragraph}[runin]{\normalsize\bfseries}{\theparagraph}{10pt}{}       % a heading run into its paragraph
\titlespacing*{\paragraph}{0pt}{10pt plus 1.46pt minus 1.46pt}{10pt}

% Math, tables and figures. A table or figure spans the text width, or the text width over the golden ratio with a
% caption of the same width. Its text is \small, as is its caption: above a table, below a figure.
\RequirePackage{amsmath}
\RequirePackage{booktabs}
\RequirePackage{graphicx}
\RequirePackage{pgf}
\RequirePackage{caption}
\DeclareCaptionLabelSeparator{salt}{.\hspace{4.86pt}}
\captionsetup{font=small,labelfont=bf,labelsep=salt,skip=10pt plus 1.46pt minus 1.46pt}
\captionsetup[table]{position=top}
\g@addto@macro\@floatboxreset{\small}   % after LaTeX resets each table and figure to \normalsize
\setlength\tabcolsep{5pt}               % the smallest gap between columns is 10pt; full-width tables spread the rest
\setlength\arraycolsep{5pt}             % the same in math arrays
\setlength\heavyrulewidth{0.81pt}       % top and bottom rules
\setlength\lightrulewidth{0.5pt}        % middle rules, as thin as a figure's axes
\setlength\cmidrulewidth{0.31pt}
\setlength\aboverulesep{1.86pt}
\setlength\belowrulesep{3.00pt}
\setlength\defaultaddspace{4.86pt}      % \addlinespace, between groups of rows
\setlength\jot{3.00pt}                  % between the lines of a multi-line equation
\setlength\floatsep{16.18pt plus 2.36pt minus 2.36pt}       % between two floats
\setlength\textfloatsep{20.58pt plus 3.00pt minus 3.00pt}   % between a float and the text
\setlength\intextsep{20.58pt plus 3.00pt minus 3.00pt}
\setlength\@fpsep{16.18pt plus 2fil}                        % between floats on a page of floats only
\renewcommand\topfraction{0.85}
\renewcommand\textfraction{0.15}

% Citations: author-year, formatted by ACL's style, with each title linked to its DOI. Entries are list items, with a
% hanging indent of the one indent.
\RequirePackage[round,sort]{natbib}
\bibliographystyle{acl_natbib}
\setlength\bibsep{4.86pt}
\setlength\bibhang{16.18pt}
\renewcommand\bibfont{\small}

% Links: dark blue, with the PDF's title and author taken from \title and \author, and its language set to English
\RequirePackage{xcolor}
\PassOptionsToPackage{hyphens}{url}
\definecolor{saltlink}{RGB}{0,62,126}
\RequirePackage[colorlinks,linkcolor=saltlink,citecolor=saltlink,urlcolor=saltlink,pdfusetitle,
  pdflang={en-US}]{hyperref}
\urlstyle{same}
\RequirePackage[capitalise,noabbrev]{cleveref}
