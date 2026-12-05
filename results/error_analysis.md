# TruthLens: Error Analysis on Held-Out Test Set (results/full.csv)

This document provides an exhaustive breakdown of every incorrect prediction made by the `full` system on the held-out test split (19 errors out of 62 claims, accuracy: 69.4%).

For each error, we report the claim text, gold label, predicted label, confidence (calibrated & raw), and the retrieved evidence titles and URLs retrieved from the disk cache (`.cache/truthlens.sqlite`).

---

### Error 1: `American Library Association is anything except a library association.`
- **Gold Label:** `REFUTED`
- **Predicted Label:** `SUPPORTED`
- **Calibrated Confidence:** `65.1%` (Raw Model Confidence: `95.0%`)
- **Error Category:** Stance Contradiction / Semantic Misalignment
- **Generated Queries:** `what is the American Library Association`, `is the American Library Association a library association`
- **Retrieved Evidence:**
  - [Association football](https://en.wikipedia.org/wiki/Association_football) *(wikipedia)*
  - [Library acquisitions](https://en.wikipedia.org/wiki/Library_acquisitions) *(wikipedia)*
  - [Library of Congress Classification](https://en.wikipedia.org/wiki/Library_of_Congress_Classification) *(wikipedia)*
  - [American Library Association - Wikipedia](https://en.wikipedia.org/wiki/American_Library_Association) *(web)*
  - [American Library Association Fact Sheet | ALAAmerican Library AssociationTHE AMERICAN LIBRARY ASSOCIATIONAmerican Library Association | Springer Nature LinkTHE AMERICAN LIBRARY ASSOCIATIONAmerican Library Association - Nonprofit Explorer - ProPublica](https://www.ala.org/news/american-library-association-fact-sheet) *(web)*
  - [American Library Association](https://www.ala.org/) *(web)*

### Error 2: `Edgar Wright is a Gemini.`
- **Gold Label:** `NOT_ENOUGH_INFO`
- **Predicted Label:** `REFUTED`
- **Calibrated Confidence:** `67.4%` (Raw Model Confidence: `100.0%`)
- **Error Category:** FEVER Label Mismatch / Open-Web Discovery (Gold is NEI, Model found external evidence)
- **Generated Queries:** `Edgar Wright birth date`, `Is Edgar Wright a Gemini`
- **Retrieved Evidence:**
  - [Buzz Aldrin](https://en.wikipedia.org/wiki/Buzz_Aldrin) *(wikipedia)*
  - [Edgar Mitchell](https://en.wikipedia.org/wiki/Edgar_Mitchell) *(wikipedia)*
  - [Neil Armstrong](https://en.wikipedia.org/wiki/Neil_Armstrong) *(wikipedia)*
  - [Edgar Wright - Wikipedia](https://en.wikipedia.org/wiki/Edgar_Wright) *(web)*
  - [Astro Charts — Edgar Wright's birth chart](https://astro-charts.com/persons/chart/edgar-wright/) *(web)*
  - [Astrology birth chart for Edgar Wright - astridsigns.com](https://www.astridsigns.com/person/edgar-wright) *(web)*

### Error 3: `No Way Out was canceled in 1997.`
- **Gold Label:** `NOT_ENOUGH_INFO`
- **Predicted Label:** `REFUTED`
- **Calibrated Confidence:** `67.4%` (Raw Model Confidence: `100.0%`)
- **Error Category:** FEVER Label Mismatch / Open-Web Discovery (Gold is NEI, Model found external evidence)
- **Generated Queries:** `No Way Out canceled 1997`, `Was No Way Out canceled in 1997?`
- **Retrieved Evidence:**
  - [Baby's Day Out](https://en.wikipedia.org/wiki/Baby's_Day_Out) *(wikipedia)*
  - [List of television series canceled after one episode](https://en.wikipedia.org/wiki/List_of_television_series_canceled_after_one_episode) *(wikipedia)*
  - [Sean Combs](https://en.wikipedia.org/wiki/Sean_Combs) *(wikipedia)*
  - [No Way Out (Puff Daddy album) - Wikipedia](https://en.wikipedia.org/wiki/No_Way_Out_(Puff_Daddy_album)) *(web)*
  - [No Way Out (1987 film) - Wikipedia](https://en.wikipedia.org/wiki/No_Way_Out_(1987_film)) *(web)*
  - [No Way Out | Hip Hop Wiki | FandomNo Way Out (1987 film) - WikipediaNo Way Out (1987) - Full cast & crew - IMDbPuff Daddy & The Family – No Way Out (July 1, 1997)Puff Daddy - No Way Out (1997): A 25th Anniversary Look BackPuff Daddy's No Way Out: 20 Facts About Sean Combs' Debut Album](https://hip-hop-music.fandom.com/wiki/No_Way_Out) *(web)*

### Error 4: `Angelsberg is the largest city in Luxembourg.`
- **Gold Label:** `NOT_ENOUGH_INFO`
- **Predicted Label:** `REFUTED`
- **Calibrated Confidence:** `67.4%` (Raw Model Confidence: `100.0%`)
- **Error Category:** FEVER Label Mismatch / Open-Web Discovery (Gold is NEI, Model found external evidence)
- **Generated Queries:** `largest city in Luxembourg`, `is Angelsberg a city in Luxembourg`
- **Retrieved Evidence:**
  - [Munsbach Castle](https://en.wikipedia.org/wiki/Munsbach_Castle) *(wikipedia)*
  - [Same-sex marriage in Luxembourg](https://en.wikipedia.org/wiki/Same-sex_marriage_in_Luxembourg) *(wikipedia)*
  - [Angelsberg - Wikipedia](https://en.wikipedia.org/wiki/Angelsberg) *(web)*
  - [Angelsberg — Wikipédia](https://fr.wikipedia.org/wiki/Angelsberg) *(web)*
  - [List of cities in Luxembourg - Wikipedia](https://en.wikipedia.org/wiki/List_of_cities_in_Luxembourg) *(web)*
  - [Angelsberg (Fischbach) – Wikipedia](https://de.wikipedia.org/wiki/Angelsberg_(Fischbach)) *(web)*

### Error 5: `Nestor Carbonell was in two movies.`
- **Gold Label:** `SUPPORTED`
- **Predicted Label:** `REFUTED`
- **Calibrated Confidence:** `67.4%` (Raw Model Confidence: `100.0%`)
- **Error Category:** Stance Contradiction / Semantic Misalignment
- **Generated Queries:** `Nestor Carbonell filmography`, `how many movies has Nestor Carbonell been in`
- **Retrieved Evidence:**
  - [Bandit (film)](https://en.wikipedia.org/wiki/Bandit_(film)) *(wikipedia)*
  - [Kristoffer Polaha](https://en.wikipedia.org/wiki/Kristoffer_Polaha) *(wikipedia)*
  - [The Rip (film)](https://en.wikipedia.org/wiki/The_Rip_(film)) *(wikipedia)*
  - [Néstor Carbonell](https://en.wikipedia.org/wiki/Néstor_Carbonell) *(wikipedia)*
  - [Paz Vega](https://en.wikipedia.org/wiki/Paz_Vega) *(wikipedia)*
  - [Shannon Kenny](https://en.wikipedia.org/wiki/Shannon_Kenny) *(wikipedia)*

### Error 6: `Heavy Metal music was first developed in the United Kingdom.`
- **Gold Label:** `NOT_ENOUGH_INFO`
- **Predicted Label:** `SUPPORTED`
- **Calibrated Confidence:** `62.8%` (Raw Model Confidence: `90.0%`)
- **Error Category:** FEVER Label Mismatch / Open-Web Discovery (Gold is NEI, Model found external evidence)
- **Generated Queries:** `origin of heavy metal music`, `was heavy metal developed in the UK`
- **Retrieved Evidence:**
  - [Heavy metal genres](https://en.wikipedia.org/wiki/Heavy_metal_genres) *(wikipedia)*
  - [Heavy metal music](https://en.wikipedia.org/wiki/Heavy_metal_music) *(wikipedia)*
  - [List of power metal bands](https://en.wikipedia.org/wiki/List_of_power_metal_bands) *(wikipedia)*
  - [Music of the United Kingdom (1970s) - Wikipedia](https://en.wikipedia.org/wiki/Music_of_the_United_Kingdom_(1970s)) *(web)*
  - [The History of Heavy Metal – Origins, Bands, and Early ...](https://www.musicianwave.com/history-of-heavy-metal/) *(web)*
  - [The Complete History of Heavy Metal: From the 70s to the ...](https://www.rockandart.org/history-of-heavy-metal-uk-subgenres-rebellion/) *(web)*

### Error 7: `Kim Jong-il has reached a stage of biological function.`
- **Gold Label:** `NOT_ENOUGH_INFO`
- **Predicted Label:** `REFUTED`
- **Calibrated Confidence:** `67.4%` (Raw Model Confidence: `100.0%`)
- **Error Category:** FEVER Label Mismatch / Open-Web Discovery (Gold is NEI, Model found external evidence)
- **Generated Queries:** `Is Kim Jong-il alive`, `Kim Jong-il death date`
- **Retrieved Evidence:**
  - [History of North Korea](https://en.wikipedia.org/wiki/History_of_North_Korea) *(wikipedia)*
  - [North Korea](https://en.wikipedia.org/wiki/North_Korea) *(wikipedia)*
  - [North Korean cult of personality](https://en.wikipedia.org/wiki/North_Korean_cult_of_personality) *(wikipedia)*
  - [Kim Jong Il - Wikipedia](https://en.wikipedia.org/wiki/Kim_Jong_Il) *(web)*
  - [Death and state funeral of Kim Jong Il - Wikipedia](https://en.wikipedia.org/wiki/Death_and_state_funeral_of_Kim_Jong_Il) *(web)*
  - [Kim Jong Il | Biography & Facts | BritannicaMystery has surrounded Kim Jong Il - CNN.comKim Jong-il death: An anxious moment in Asia - BBC NewsKim Jong-il: man of implausible talents | Human Rights | Al ...Kim Jong Il Has A "Serious Health Problem" - CBS News](https://www.britannica.com/biography/Kim-Jong-Il) *(web)*

### Error 8: `The Boeing 767 is used for cargo transport.`
- **Gold Label:** `NOT_ENOUGH_INFO`
- **Predicted Label:** `SUPPORTED`
- **Calibrated Confidence:** `67.4%` (Raw Model Confidence: `100.0%`)
- **Error Category:** FEVER Label Mismatch / Open-Web Discovery (Gold is NEI, Model found external evidence)
- **Generated Queries:** `Boeing 767 cargo transport`, `is Boeing 767 used for cargo`
- **Retrieved Evidence:**
  - [Boeing 767](https://en.wikipedia.org/wiki/Boeing_767) *(wikipedia)*
  - [Boeing KC-46 Pegasus](https://en.wikipedia.org/wiki/Boeing_KC-46_Pegasus) *(wikipedia)*
  - [Boeing KC-767](https://en.wikipedia.org/wiki/Boeing_KC-767) *(wikipedia)*
  - [Boeing 767 Cargo Aircraft – The Global Workhorse of Modern ...](https://safefly.aero/boeing-767-cargo-aircraft/) *(web)*
  - [Boeing 767 Freighter: Inside The Cargo Workhorse - Simple Flying](https://simpleflying.com/inside-boeing-767-freighter/) *(web)*
  - [Why Boeing Is Still Producing The 767 Freighter More Than A ...](https://simpleflying.com/why-boeing-still-builds-767-freighter/) *(web)*

### Error 9: `Sky UK is a company which serves a sovereign country in western Asia.`
- **Gold Label:** `NOT_ENOUGH_INFO`
- **Predicted Label:** `REFUTED`
- **Calibrated Confidence:** `62.8%` (Raw Model Confidence: `90.0%`)
- **Error Category:** FEVER Label Mismatch / Open-Web Discovery (Gold is NEI, Model found external evidence)
- **Generated Queries:** `What is Sky UK?`, `Does Sky UK serve a country in western Asia?`
- **Retrieved Evidence:**
  - [List of countries with McDonald's restaurants](https://en.wikipedia.org/wiki/List_of_countries_with_McDonald's_restaurants) *(wikipedia)*
  - [List of national flags of sovereign states](https://en.wikipedia.org/wiki/List_of_national_flags_of_sovereign_states) *(wikipedia)*
  - [Sovereign citizen movement](https://en.wikipedia.org/wiki/Sovereign_citizen_movement) *(wikipedia)*
  - [Sky UK - Wikipedia](https://en.wikipedia.org/wiki/Sky_UK) *(web)*
  - [Sky Group - Wikipedia](https://en.wikipedia.org/wiki/Sky_Group) *(web)*
  - [Sky UK - Simple English Wikipedia, the free encyclopedia](https://simple.wikipedia.org/wiki/Sky_UK) *(web)*

### Error 10: `Salman Rushdie wrote a novel in English in 1981.`
- **Gold Label:** `NOT_ENOUGH_INFO`
- **Predicted Label:** `SUPPORTED`
- **Calibrated Confidence:** `67.4%` (Raw Model Confidence: `100.0%`)
- **Error Category:** FEVER Label Mismatch / Open-Web Discovery (Gold is NEI, Model found external evidence)
- **Generated Queries:** `Salman Rushdie novel 1981`, `Did Salman Rushdie write a novel in 1981`
- **Retrieved Evidence:**
  - [English novel](https://en.wikipedia.org/wiki/English_novel) *(wikipedia)*
  - [Kazuo Ishiguro](https://en.wikipedia.org/wiki/Kazuo_Ishiguro) *(wikipedia)*
  - [Salman Rushdie](https://en.wikipedia.org/wiki/Salman_Rushdie) *(wikipedia)*
  - [Midnight's Children - Wikipedia](https://en.wikipedia.org/wiki/Midnight's_Children) *(web)*
  - [Midnight's Children - Salman Rushdie - Google BooksMidnight's Children: A Novel - Salman Rushdie - Google BooksMidnight's Children by Salman Rushdie | Open LibraryMidnight's Children - The Booker PrizesMidnight’s Children | Magical Realism, India, Partition ...](https://books.google.com/books/about/Midnight_s_Children.html?id=S2u3hqmYCvkC) *(web)*
  - [Midnight's Children: A Novel - Salman Rushdie - Google BooksMidnight's Children by Salman Rushdie | Open LibraryMidnight's Children - The Booker PrizesMidnight’s Children | Magical Realism, India, Partition ...](https://books.google.com/books/about/Midnight_s_Children.html?id=dztbAAAAMAAJ) *(web)*

### Error 11: `Sarah Hyland attended a public school in Chinatown.`
- **Gold Label:** `REFUTED`
- **Predicted Label:** `NOT_ENOUGH_INFO`
- **Calibrated Confidence:** `65.1%` (Raw Model Confidence: `95.0%`)
- **Error Category:** Retrieval Sparsity / Grounding Guard Downgrade (Gold has evidence, Model abstained or found insufficient evidence)
- **Generated Queries:** `Sarah Hyland education history`, `Did Sarah Hyland attend a public school in Chinatown?`
- **Retrieved Evidence:**
  - [Cambridge Film Festival](https://en.wikipedia.org/wiki/Cambridge_Film_Festival) *(wikipedia)*
  - [East Village, Manhattan](https://en.wikipedia.org/wiki/East_Village,_Manhattan) *(wikipedia)*
  - [List of films impacted by the COVID-19 pandemic](https://en.wikipedia.org/wiki/List_of_films_impacted_by_the_COVID-19_pandemic) *(wikipedia)*
  - [Sarah Hyland - Wikipedia](https://en.wikipedia.org/wiki/Sarah_Hyland) *(web)*
  - [High School to Hollywood: Sarah Hyland ⋆ College Magazine](https://www.collegemagazine.com/high-school-hollywood-sarah-hyland/) *(web)*
  - [The Untold Truth Of Sarah Hyland](https://www.thelist.com/210589/the-untold-truth-of-sarah-hyland/) *(web)*

### Error 12: `The Burj Khalifa is in disuse.`
- **Gold Label:** `NOT_ENOUGH_INFO`
- **Predicted Label:** `REFUTED`
- **Calibrated Confidence:** `67.4%` (Raw Model Confidence: `100.0%`)
- **Error Category:** FEVER Label Mismatch / Open-Web Discovery (Gold is NEI, Model found external evidence)
- **Generated Queries:** `is Burj Khalifa in use`, `current status of Burj Khalifa`
- **Retrieved Evidence:**
  - [Palace of the Republic, Berlin](https://en.wikipedia.org/wiki/Palace_of_the_Republic,_Berlin) *(wikipedia)*
  - [Burj Khalifa - Wikipedia](https://en.wikipedia.org/wiki/Burj_Khalifa) *(web)*
  - [Burj Khalifa – The Ultimate Disuse Experience](https://www.bing.com/aclick?ld=e8WJSP5bBn9PQ0Z86mHAiIRzVUCUyJFcDOvSVZ8KHa-nR2Hr6MN_DrbGsF6SLvhrDgV_K3giyPk4zmlATWwN6rcklWMWlaA7rxx8NO-McSIOT4MrlQJdQfluqqDVg3EJVvel1AMeD0sPWmlOxlwYfxsQr_lFceXGcvdX-MInRN46LqyoIdJd_n_eXLW1vOnphx6JkaXQ&u=aHR0cHMlM2ElMmYlMmZ3d3cuZ2V0eW91cmd1aWRlLmNvbSUyZmJ1cmota2hhbGlmYS1sMjcwMyUyZnN1bW1lci1hY3Rpdml0aWVzLXRjMjAyMCUyZiUzZmNtcCUzZGJpbmclMjZhZF9pZCUzZDc3NzIxOTQ4MTgzNzM0JTI2YWRncm91cF9pZCUzZDEyNDM1NDgyNzM5ODAwNDklMjZiaWRfbWF0Y2hfdHlwZSUzZGJiJTI2Y2FtcGFpZ25faWQlM2Q0MzQwNDA1NjclMjZkZXZpY2UlM2RjJTI2ZmVlZF9pdGVtX2lkJTNkJTI2a2V5d29yZCUzZC1sMjcwMyUyNTJGJTI2bG9jX2ludGVyZXN0X21zJTNkMTQzMTgzJTI2bG9jX3BoeXNpY2FsX21zJTNkMTUwMTAxJTI2bWF0Y2hfdHlwZSUzZGIlMjZtc2Nsa2lkJTNkNDZjZjgzZDUyYmEwMTU0YmQ3YzZlOGQ2N2I2YzhiMTElMjZuZXR3b3JrJTNkbyUyNnBhcnRuZXJfaWQlM2RDRDk1MSUyNnRhcmdldF9pZCUzZGRhdC0yMzI5NTIxNTQyMTAzODYxJTI2dXRtX2FkZ3JvdXAlM2RsYyUyNTNEMjcwMyUyNTNBYnVyaiUyNTIwa2hhbGlmYSUyNTdDZm4lMjUzRGYxJTI1N0NhZ3QlMjUzRGRzYSUyNnV0bV9jYW1wYWlnbiUzZGRjJTI1M0Q1NiUyNTNBYWUlMjU3Q2xjJTI1M0QyNzAzJTI1M0FidXJqJTI1MjBraGFsaWZhJTI1N0NjdCUyNTNEZHNhJTI1N0NsbiUyNTNEMjklMjUzQWVuJTI1N0N0YyUyNTNEYWxsJTI2dXRtX2tleXdvcmQlM2QtbDI3MDMlMjUyRiUyNnV0bV9tZWRpdW0lM2RwYWlkX3NlYXJjaCUyNnV0bV9xdWVyeSUzZFRoZSUyNTIwQnVyaiUyNTIwS2hhbGlmYSUyNTIwaXMlMjUyMGluJTI1MjBkaXN1c2UuJTI2dXRtX3NvdXJjZSUzZGJpbmc&rlid=46cf83d52ba0154bd7c6e8d67b6c8b11) *(web)*
  - [Is Dubai’s Burj Khalifa about to lose its crown? Abandoned ...](https://economictimes.indiatimes.com/magazines/panache/is-dubais-burj-khalifa-about-to-lose-its-crown-abandoned-skyscrapers-comeback-could-reshape-the-skyline/articleshow/121706111.cms) *(web)*
  - [Dubai's Burj Khalifa 'evicted after it tilted 22 cm', here's ...](https://www.albawaba.com/node/dubais-burj-khalifa-evicted-after-it-tilted-22-cm-heres-truth-1564462) *(web)*
  - [The Burj Khalifa: From Concept to Realit|Articles](https://amazingarchitecture.com/articles/the-burj-khalifa-from-concept-to-reality) *(web)*

### Error 13: `Franchising is regulated in the United Kingdom.`
- **Gold Label:** `NOT_ENOUGH_INFO`
- **Predicted Label:** `SUPPORTED`
- **Calibrated Confidence:** `62.8%` (Raw Model Confidence: `90.0%`)
- **Error Category:** FEVER Label Mismatch / Open-Web Discovery (Gold is NEI, Model found external evidence)
- **Generated Queries:** `is franchising regulated in the UK`, `UK franchise law`
- **Retrieved Evidence:**
  - [Franchising](https://en.wikipedia.org/wiki/Franchising) *(wikipedia)*
  - [Gambling in the United Kingdom](https://en.wikipedia.org/wiki/Gambling_in_the_United_Kingdom) *(wikipedia)*
  - [United Kingdom](https://en.wikipedia.org/wiki/United_Kingdom) *(wikipedia)*
  - [Franchising in the United Kingdom - American Bar Association](https://www.americanbar.org/content/dam/aba/publications/franchising_law_journal/fall2012/fall2012-franlawjournal-franchisinginthe-uk.authcheckdam.pdf) *(web)*
  - [Is Franchising Regulated In The UK?](https://franchise-insight.co.uk/is-franchising-regulated-in-the-uk/) *(web)*
  - [Franchising in the United Kingdom - JSTOR](https://www.jstor.org/stable/pdf/26641490.pdf) *(web)*

### Error 14: `Tim McGraw had a supporting role in the Watergate scandal.`
- **Gold Label:** `NOT_ENOUGH_INFO`
- **Predicted Label:** `REFUTED`
- **Calibrated Confidence:** `65.1%` (Raw Model Confidence: `95.0%`)
- **Error Category:** FEVER Label Mismatch / Open-Web Discovery (Gold is NEI, Model found external evidence)
- **Generated Queries:** `Tim McGraw Watergate scandal involvement`, `Was Tim McGraw involved in Watergate?`
- **Retrieved Evidence:**
  - [Democratic Party (United States)](https://en.wikipedia.org/wiki/Democratic_Party_(United_States)) *(wikipedia)*
  - [Richard Helms](https://en.wikipedia.org/wiki/Richard_Helms) *(wikipedia)*
  - [United States government group chat leaks](https://en.wikipedia.org/wiki/United_States_government_group_chat_leaks) *(wikipedia)*
  - [Watergate scandal - Wikipedia](https://en.wikipedia.org/wiki/Watergate_scandal) *(web)*
  - [Tim McGraw - Wikipedia](https://en.wikipedia.org/wiki/Tim_McGraw) *(web)*
  - [“Gavel-to-Gavel”: The Watergate Scandal and Public Television](https://americanarchive.org/exhibits/watergate/cast-of-characters) *(web)*

### Error 15: `Five major windstorms have hit Stanley Park in the past 100 years.`
- **Gold Label:** `NOT_ENOUGH_INFO`
- **Predicted Label:** `REFUTED`
- **Calibrated Confidence:** `62.8%` (Raw Model Confidence: `90.0%`)
- **Error Category:** FEVER Label Mismatch / Open-Web Discovery (Gold is NEI, Model found external evidence)
- **Generated Queries:** `major windstorms Stanley Park history`, `how many major windstorms hit Stanley Park in the last 100 years`
- **Retrieved Evidence:**
  - [2026 in the United Kingdom](https://en.wikipedia.org/wiki/2026_in_the_United_Kingdom) *(wikipedia)*
  - [Hanukkah Eve windstorm of 2006](https://en.wikipedia.org/wiki/Hanukkah_Eve_windstorm_of_2006) *(wikipedia)*
  - [Weather of 2026](https://en.wikipedia.org/wiki/Weather_of_2026) *(wikipedia)*
  - [Stanley Park - Wikipedia](https://en.wikipedia.org/wiki/Stanley_Park) *(web)*
  - [Nature's Past Episode 005: The Storm History of Stanley ParkEpisode 5: "The Storm History of Stanley Park"Nature’s Past Episode 5: The Storm History of Stanley ParkAfter the Stanley Park windstorm - City of VancouverA Devastating History of Stanley Park - Forbidden VancouverStanley Park - Wikipedia10 years since major windstorm hit Stanley Park - Global News](https://yorkspace.library.yorku.ca/items/c48782ee-2fc2-4d7e-8528-7cf36eaf720f/full) *(web)*
  - [Episode 5: "The Storm History of Stanley Park"](https://www.environmentandsociety.org/mml/episode-5-storm-history-stanley-park) *(web)*

### Error 16: `Mercedes-Benz is an automobile driver.`
- **Gold Label:** `NOT_ENOUGH_INFO`
- **Predicted Label:** `SUPPORTED`
- **Calibrated Confidence:** `62.8%` (Raw Model Confidence: `90.0%`)
- **Error Category:** FEVER Label Mismatch / Open-Web Discovery (Gold is NEI, Model found external evidence)
- **Generated Queries:** `what is Mercedes-Benz`, `is Mercedes-Benz an automobile driver`
- **Retrieved Evidence:**
  - [Mercedes-Benz](https://en.wikipedia.org/wiki/Mercedes-Benz) *(wikipedia)*
  - [Mercedes-Benz EQS](https://en.wikipedia.org/wiki/Mercedes-Benz_EQS) *(wikipedia)*
  - [Mercedes-Benz W116](https://en.wikipedia.org/wiki/Mercedes-Benz_W116) *(wikipedia)*
  - [Bertha Benz - Wikipedia](https://en.wikipedia.org/wiki/Bertha_Benz) *(web)*
  - [Mercedes-Benz Cars and SUVs: Reviews, Pricing, and Specs](https://www.caranddriver.com/mercedes-benz) *(web)*
  - [Navigation and driving assistance merge. - Mercedes-Benz Group](https://group.mercedes-benz.com/technology/autonomous-driving/driving/mb-drive-assist-pro.html) *(web)*

### Error 17: `Pythagoras wasn't a philosopher.`
- **Gold Label:** `REFUTED`
- **Predicted Label:** `SUPPORTED`
- **Calibrated Confidence:** `62.8%` (Raw Model Confidence: `90.0%`)
- **Error Category:** Stance Contradiction / Semantic Misalignment
- **Generated Queries:** `Was Pythagoras a philosopher?`, `Pythagoras profession`
- **Retrieved Evidence:**
  - [Jagiellonian University](https://en.wikipedia.org/wiki/Jagiellonian_University) *(wikipedia)*
  - [List of common misconceptions about science, technology, and mathematics](https://en.wikipedia.org/wiki/List_of_common_misconceptions_about_science,_technology,_and_mathematics) *(wikipedia)*
  - [List of stock characters](https://en.wikipedia.org/wiki/List_of_stock_characters) *(wikipedia)*
  - [Pythagoras - Wikipedia](https://en.wikipedia.org/wiki/Pythagoras) *(web)*
  - [Pythagoreanism - Wikipedia](https://en.wikipedia.org/wiki/Pythagoreanism) *(web)*
  - [Pythagoras: The Truth Behind the “First Vegan” Greek Philosopher](https://greekreporter.com/2026/11/06/pythagoras-vegan-greek-philosopher/) *(web)*

### Error 18: `The Republic of Macedonia is far from the Balkan Peninsula.`
- **Gold Label:** `REFUTED`
- **Predicted Label:** `SUPPORTED`
- **Calibrated Confidence:** `62.8%` (Raw Model Confidence: `90.0%`)
- **Error Category:** Stance Contradiction / Semantic Misalignment
- **Generated Queries:** `location of Republic of Macedonia`, `is North Macedonia on the Balkan Peninsula`
- **Retrieved Evidence:**
  - [Balkans](https://en.wikipedia.org/wiki/Balkans) *(wikipedia)*
  - [North Macedonia](https://en.wikipedia.org/wiki/North_Macedonia) *(wikipedia)*
  - [Open Balkan](https://en.wikipedia.org/wiki/Open_Balkan) *(wikipedia)*
  - [2001 insurgency in Macedonia](https://en.wikipedia.org/wiki/2001_insurgency_in_Macedonia) *(wikipedia)*
  - [Macedonia naming dispute](https://en.wikipedia.org/wiki/Macedonia_naming_dispute) *(wikipedia)*
  - [Macedonia - Wikipedia](https://en.wikipedia.org/wiki/Macedonia) *(web)*

### Error 19: `Simon Pegg is a dancer.`
- **Gold Label:** `NOT_ENOUGH_INFO`
- **Predicted Label:** `REFUTED`
- **Calibrated Confidence:** `65.1%` (Raw Model Confidence: `95.0%`)
- **Error Category:** FEVER Label Mismatch / Open-Web Discovery (Gold is NEI, Model found external evidence)
- **Generated Queries:** `is Simon Pegg a dancer`, `Simon Pegg profession`
- **Retrieved Evidence:**
  - [Dave Pegg](https://en.wikipedia.org/wiki/Dave_Pegg) *(wikipedia)*
  - [Paul (2011 film)](https://en.wikipedia.org/wiki/Paul_(2011_film)) *(wikipedia)*
  - [Spaced](https://en.wikipedia.org/wiki/Spaced) *(wikipedia)*
  - [Simon Pegg - Wikipedia](https://en.wikipedia.org/wiki/Simon_Pegg) *(web)*
  - [Simon Pegg filmography - Wikipedia](https://en.wikipedia.org/wiki/Simon_Pegg_filmography) *(web)*
  - [Simon Pegg - IMDbSimon Pegg - Dance With Me - YouTubeSimon Pegg - Big Train- Dance - YouTubeSimon Pegg filmography - WikipediaSimon Pegg - Biography - IMDbPeggster | Official website for Simon Pegg](https://www.imdb.com/name/nm0670408/) *(web)*
