<p align="center">
  <img src="skin.master.work/media/masterwork_mark.png" width="140" alt="MasterWork Logo" />
</p>

<h1 align="center">MasterWork (<code>skin.master.work</code>)</h1>

<p align="center">
  MasterWork is a Poster-centric skin focusing solely on Movies and TV, maximizing space wherever possible to give you the biggest posters, at every common aspect ratio, and even uncommon ones! <b>12 supported aspect ratios</b> (<code>4:5</code>, <code>1:1</code>, <code>5:4</code>, <code>4:3</code>, <code>3:2</code>, <code>16:10</code>, <code>16:9</code>, <code>17:9</code>, <code>18:9</code>, <code>19.5:9</code>, <code>21:9</code>, and <code>32:9</code>).
</p>

---

This skin was the product of about 3 weeks of banging my head against the wall for 20 hours every day. I was quite frustrated how few skins had proper big poster views, and especially ones that supported more than 16:9. I made my own viewtype first about a month ago by modifying an unused viewtype in a skin, but was also annoyed at its visual language breaking on non-ultrawide ratios, and so eventually decided to try my hand at making a skin myself. This is a HEAVILY modified and stripped down (to focus on playing your local movies and TV library) version of the [Lucent](https://github.com/djdirty60/Lucent) skin by djdirty60, since it had a aesthetic I liked, and it was wholly independent so I didn't have to deal with dependencies on external plugins or resources. And here it is. I hope you have fun with it!

***NOTE:*** At this time this skin does not support Music or PVR features or other non-Movie/TV explicitly, though at least music support via additional library views may be added in the future. This is still a work in progress and things are likely to change, but I'm happy to receive any bug reports or ideas on improving the user experience.

Tested on Kodi 22 Master.

## Features
- **True Multi-Aspect-Ratio Layouts**: Native responsive views, dialogs, OSD bars, and dock placement (Left, Right, Top, Bottom) tailored for various ratios like tall (`4:5`), standard (`16:9`), and ultrawide (`21:9` / `32:9`) displays.
- **Poster-Centric Library & Widgets**: Large posters, dynamic poster-color ambient glow and focus rings, inline trailers on focus, and customizable Home rows.
- **Full Info & Cast Pages**: Rich metadata, media codec/HDR flags, collection shelves, studio pages, custom widgets and filters to display the filmographies of writers and composers along with Kodi's native support for director filmographies (This requires either local NFOs with proper tags -- I use tinymediamanager -- or API keys from OMDb, MDBList, or TMDb. Composers are recognized either tagged as composer, or under crew/other tags with composer/music by as the role/subrole.).
- **Custom Fonts & Intro**: Bundled **Inter**, **IBM Plex Serif**, and **iMWritingMono Nerd Font**.
- **Lots of built-in customization**: Don't like the menu on the left? Move it to any side of the screen. Don't like that it stays black? Have it follow your accent color. Don't like a built-in row/widget? Change it to whatever you want. There's SO much more but I'll let you find out yourself.

## Installation (Repo Method)
1. Download **`repository.masterwork-1.0.1.zip`** from the [Releases](../../releases) page, or enter "https://jamiesturn.github.io/skin.master.work/" (with the trailing slash /) in Kodi's file manger and give it whatever name you like.
2. In Kodi, enable **Settings → System → Add-ons → Unknown sources**.
3. Go to **Add-ons → Install from zip file** and browse to and select `repository.masterwork-1.0.1.zip` if you downloaded the zip, or go to whatever you named the source and install the repo.
4. Then back out, go to Install From Repository and install the skin.

## Installation (ZIP Method)
1. Download **`skin.master.work-0.75.zip`** from the [Releases](../../releases) page.
2. In Kodi, enable **Settings → System → Add-ons → Unknown sources**.
3. Go to **Add-ons → Install from zip file** and select `skin.master.work-0.75.zip`.
4. Confirm **Yes** when Kodi asks to switch to **MasterWork**.

## Screenshots (Various Views Across 3 Aspect Ratios)

<details open>
<summary><b>21:9 Ultrawide (21 screenshots)</b></summary>

### Episode Cards
![Episode Cards (21x9)](screenshots/21x9/episodecards.png)

### List with Flags
![List with Flags (21x9)](screenshots/21x9/episodeflags.png)

### Episodes Row
![Episodes Row (21x9)](screenshots/21x9/episoderow.png)

### Episode Timeline
![Episode Timeline (21x9)](screenshots/21x9/episodetimeline.png)

### Fanart Horizontal
![Fanart Horizontal (21x9)](screenshots/21x9/fanarthorizontal.png)

### Home Screen
![Home Screen (21x9)](screenshots/21x9/home.png)

### Info Page — Cast & Crew
![Info Page — Cast & Crew (21x9)](screenshots/21x9/infoview2.png)

### Info Page — Similar & Collections
![Info Page — Similar & Collections (21x9)](screenshots/21x9/infoview3.png)

### Landscape View
![Landscape View (21x9)](screenshots/21x9/landscape.png)

### Landscape Showcase
![Landscape Showcase (21x9)](screenshots/21x9/landshowcase.png)

### List View
![List View (21x9)](screenshots/21x9/list.png)

### Mosaic View
![Mosaic View (21x9)](screenshots/21x9/mosiac.png)

### Posters View
![Posters View (21x9)](screenshots/21x9/posters.png)

### Poster Wall
![Poster Wall (21x9)](screenshots/21x9/posterwall.png)

### Progress Rings
![Progress Rings (21x9)](screenshots/21x9/progressrings.png)

### Search Screen
![Search Screen (21x9)](screenshots/21x9/search.png)

### Title Card View
![Title Card View (21x9)](screenshots/21x9/titlecard.png)

### Two-Pane List
![Two-Pane List (21x9)](screenshots/21x9/twopanelist.png)

### Two-Pane Shift
![Two-Pane Shift (21x9)](screenshots/21x9/twopaneshift.png)

### Portrait / Ultrawide Showcase
![Portrait / Ultrawide Showcase (21x9)](screenshots/21x9/ultrawideshowcase.png)

### Movie / Show Info Page
![Movie / Show Info Page (21x9)](screenshots/21x9/videoinfo1.png)

</details>

<details>
<summary><b>32:9 Super-Ultrawide (10 screenshots)</b></summary>

### Episode Cards
![Episode Cards (32x9)](screenshots/32x9/episodecards.png)

### Fanart Horizontal
![Fanart Horizontal (32x9)](screenshots/32x9/fanarthorizontal.png)

### Landscape View
![Landscape View (32x9)](screenshots/32x9/landscape.png)

### Landscape Showcase
![Landscape Showcase (32x9)](screenshots/32x9/landshowcase.png)

### List View
![List View (32x9)](screenshots/32x9/list.png)

### Posters View
![Posters View (32x9)](screenshots/32x9/posters.png)

### Poster Wall
![Poster Wall (32x9)](screenshots/32x9/posterwall.png)

### Title Card View
![Title Card View (32x9)](screenshots/32x9/titlecard.png)

### Two-Pane Shift
![Two-Pane Shift (32x9)](screenshots/32x9/twopaneshift.png)

### Portrait / Ultrawide Showcase
![Portrait / Ultrawide Showcase (32x9)](screenshots/32x9/ultrawideshowcase.png)

</details>

<details>
<summary><b>4:5 Tall / Portrait (14 screenshots)</b></summary>

### Episode Cards
![Episode Cards (4x5)](screenshots/4x5/episodecards.png)

### Episode List
![Episode List (4x5)](screenshots/4x5/episodelist.png)

### Episode Timeline
![Episode Timeline (4x5)](screenshots/4x5/episodetimeline.png)

### Fanart Horizontal
![Fanart Horizontal (4x5)](screenshots/4x5/fanarthorizontal.png)

### Home Screen (Layout 1)
![Home Screen (Layout 1) (4x5)](screenshots/4x5/home1.png)

### Home Screen (Layout 2)
![Home Screen (Layout 2) (4x5)](screenshots/4x5/home3.png)

### List View
![List View (4x5)](screenshots/4x5/list.png)

### Posters View
![Posters View (4x5)](screenshots/4x5/posters.png)

### Poster Wall
![Poster Wall (4x5)](screenshots/4x5/posterwall.png)

### Search Screen
![Search Screen (4x5)](screenshots/4x5/search.png)

### Title Card View
![Title Card View (4x5)](screenshots/4x5/titlecard.png)

### Two-Pane Shift
![Two-Pane Shift (4x5)](screenshots/4x5/twopaneshift.png)

### Portrait Showcase (Pure Black)
![Portrait Showcase (Pure Black) (4x5)](screenshots/4x5/ultrawideshowcase-black.png)

### Portrait / Ultrawide Showcase
![Portrait / Ultrawide Showcase (4x5)](screenshots/4x5/ultrawideshowcase.png)

</details>

## Future Roadmap to 1.0 and beyond
- Stripping out legacy code and cleaning up the rest of the skin.
- Ensuring consistent behavior for every element of the screen (making sure every popup and dialogue box is centered and follows the user's chosen color scheme)
- Making a new viewtype with big reflective posters, and ones with much cleaner visual arrangements and less informationally dense.
- Streamlining options menu to be more intuitive and removing dead/deprecated settings.
- A universal search box that can search every kind of media and its information including cast and crew and tags so you can find whoever and whatever you're looking for in the way that works for you.
- Settings to reduce/turn off background blur strength.
- Redesigning the VideoOSD.
- Refactoring the skin to slim down the code and make it more human readable and adding comments wherever possible.
- Some more polish and visual clutter cleanup.
- Proper touch support on home screen.

## DISCLAIMER
The underlying codebase of Lucent was generated by Claude. During my modifications, an exclusively-local LLM was used in diagnosing issues, bugfixing, creating custom Python scripts for specific features, and parsing complex visibility conditions since many files were over 20,000 lines long. The added Python scripts here mostly integrate features on top of Kodi's existing base since there was no native way to achieve my goals (like making horizontal text boxes scroll after a delay, or blurring backgrounds behind artwork on different ratios without just scaling the image and ruining the artwork.) and I was building mostly off of Lucent's codebase so it made sense to use its elements instead of writing and bugfixing my own implementations from scratch. While XML is largely easy to read and understand and nothing went in that I didn't understand or audit myself, Python is less so for me, and if you're wary, I would suggest auditing the scripts yourself. Perhaps one day these will get a full human rewrite if my Python skills get good enough and the refactoring is a success.

## License & Credits
- **Skin Code & Layout**: GNU General Public License v2.0 or later ([`LICENSE.txt`](skin.master.work/LICENSE.txt)), derived from [Lucent](https://github.com/djdirty60/Lucent) and Team Kodi Estuary.
- **Fonts & Third-Party Notices**: SIL Open Font License 1.1 / MIT — see [`THIRD_PARTY_LICENSES.txt`](skin.master.work/THIRD_PARTY_LICENSES.txt).
