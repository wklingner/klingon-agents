
### cobs-architect (round 1)

**Klingon check:**
- `NSA wej DIch vIlo'`: `DIch` makes an ordinal (normally written `wejDIch`), so this says "the third NSA", not "three NSA branches". Suggested: `wej NSA 'ay' vIlo'` ("I use three NSA parts").
- `COBS wIv`: in object-verb-subject order, this reads "[someone] chooses COBS". For "COBS chooses", use `wIv COBS`.
- `compression, selection je NoPE lo'`: the subject must follow the verb. Suggested: `NoPE lo' compression, selection je`.
- `vIQaplaHbe'`: `Qap` ("work, function") takes no object here, so `vI-` doesn't fit. Suggested: `vIQapmoHlaHbe'` ("I cannot make it work").

**Matches EN line:** partly. The main points agree, but the Klingon leaves out the gate, parameter count, context size, training details and `.gitignore`, and says nothing about committing or pushing.

**Deutsch:** Ich habe model/ und train/ erstellt. Ich verwende [das dritte NSA; laut EN: drei NSA-Zweige]: compression, top-k selection, sliding window. [Jemand] wählt COBS: block mean key und low-rank covariance; compression und selection verwenden NoPE. Ich habe den CPU smoke test geschrieben, aber ich kann ihn nicht zum Laufen bringen. Ich brauche die Erlaubnis, python3.11 zu verwenden. Ich verwende das lab nicht.

**Français:** J'ai créé model/ et train/. J'utilise [le troisième NSA ; d'après EN : trois branches NSA] : compression, top-k selection, sliding window. [Quelqu'un] choisit COBS : block mean key et low-rank covariance ; compression et selection utilisent NoPE. J'ai écrit le CPU smoke test, mais je n'arrive pas à le faire fonctionner. J'ai besoin de l'autorisation d'utiliser python3.11. Je n'utilise pas le lab.

**English:** I created model/ and train/. I use [the third NSA; per EN: three NSA branches]: compression, top-k selection, sliding window. [Someone] chooses COBS: block mean key and low-rank covariance; compression and selection use NoPE. I wrote the CPU smoke test, but I cannot make it work. I need permission to use python3.11. I do not use the lab.

### cobs-architect (round 2)

**Klingon check:**
- `COBS mI' ghItlh rap`: a verb after a noun describes it ("the same COBS number text"), so this is not a full sentence. For "is the same", use `rap COBS mI' ghItlh`. It also doesn't say what it is the same as.
- `ngoDmey`: this is correct Klingon for "facts", but the EN line means the paper.
- `vIQaplaHbe'`: use `vIQapmoHlaHbe'`.

**Matches EN line:** partly. The change from 8 to 16 and the need for approval agree, but the Klingon says "facts" instead of the paper and omits the file names, the 512 tokens, that nothing else needed changing, and that nothing was pushed or trained.

**Deutsch:** Ich habe die Fakten gelesen und den Computertext geprüft. [Derselbe COBS-Zahlentext]; ich habe top_k geändert: Ich habe 8 weggenommen und 16 eingesetzt. Ich kann den smoke test nicht zum Laufen bringen. Ich brauche die Erlaubnis, python3.11 zu verwenden. Ich verwende das lab nicht.

**Français:** J'ai lu les faits et examiné le texte informatique. [Le même texte de nombres COBS] ; j'ai modifié top_k : j'ai retiré 8 et mis 16. Je n'arrive pas à faire fonctionner le smoke test. J'ai besoin de l'autorisation d'utiliser python3.11. Je n'utilise pas le lab.

**English:** I read the facts and considered the computer text. [The same COBS number text]; I changed top_k: I took out 8 and put in 16. I cannot make the smoke test work. I need permission to use python3.11. I do not use the lab.

### cobs-architect (round 1)

**Klingon check:** There is no Klingon to check. This second entry with the same heading (after round 2) is entirely in English and looks like a chat report added to the log. Because its heading duplicates the first entry's, a heading-only comparison could miss it later; a unique heading would fix that.

**Matches EN line:** no. The entry has neither an "EN:" line nor Klingon text to compare.

**Deutsch:** (kein klingonischer Text zu übersetzen)
**Français:** (aucun texte klingon à traduire)
**English:** (no Klingon text to translate)

### laurie-researcher (round 1)

**Klingon check:**
- `vIwaHlaHbe'`: I am not sure of the meaning of `waH` here, so I have left it in brackets. If "I cannot run the code" is meant, use `De'wI' ghItlh vIQapmoHlaHbe'`.
- The rest is OK.

**Matches EN line:** partly. The two files, the missing book texts and not making up data agree, but `waH` is uncertain and the Klingon omits what the script does, the missing JSONL files by name and the next step.

**Deutsch:** Ich habe data/build_laurie.py und data/style_notes.md geschrieben. Ich kann den Computertext nicht [waH; laut EN: ausführen]. Ich kann die vollständigen Bücher nicht beschaffen, daher gibt es noch keine Laurie-Daten. Ich habe keine Daten gefälscht.

**Français:** J'ai écrit data/build_laurie.py et data/style_notes.md. Je ne peux pas [waH ; d'après EN : exécuter] le texte informatique. Je ne peux pas obtenir les livres complets, il n'y a donc pas encore de données sur Laurie. Je n'ai pas falsifié de données.

**English:** I wrote data/build_laurie.py and data/style_notes.md. I cannot [waH; per EN: run] the computer text. I cannot get the complete books, so there is no Laurie data yet. I did not fake any data.

### cobs-architect (round 4)

**Klingon check:**
- `smoke test vIQap`: `Qap` ("work, succeed") takes no object here, so `vI-` doesn't fit. Suggested: `Qap smoke test`.
- `Hoch ok`: `ok` is not Klingon. Suggested: `Qapchu' Hoch` ("everything works perfectly").
- `lab`: the English word, used as a name. It can be confused with the Klingon verb `lab` ("transmit data away").
- `train Qagh`: `train` is not Klingon, and the phrase reads as "train's mistake" rather than "training failed". Suggested: `vaj ghIq Qapbe' train`.
- `ngoDmey vIchoHbe'`: this means "I did not change the facts". For code, use `ngoq vIchoHbe'`.

**Matches EN line:** partly, because the passed test, missing `tmux` and failed training agree, but the Klingon says "facts" instead of code and omits the parameter count, the exact error and the need to install `tmux`.

**Deutsch:** Der smoke test funktioniert: Alles ok. Aber ich kann das lab nicht benutzen: Auf dem Computer des lab gibt es kein tmux, also dann [train Qagh: Fehler beim Training]. Ich habe die Fakten nicht geändert.

**Français:** Le smoke test fonctionne : tout est ok. Mais je ne peux pas utiliser le lab : il n'y a pas de tmux sur l'ordinateur du lab, donc ensuite [train Qagh : erreur d'entraînement]. Je n'ai pas modifié les faits.

**English:** The smoke test works: all ok. But I cannot use the lab: there is no tmux on the lab's computer, so then [train Qagh: training error]. I did not change the facts.

### laurie-researcher (round 2)

**Klingon check:**
- `teywI'`: I am not certain this is an attested word for "file", so please verify it.
- `teywI' wej`: a number used for counting goes before the noun. Suggested: `wej Laurie De' teywI' vIchenmoHta'`.
- `pongmey Sovbe'lu'bogh`: with `-lu'` and a plural object, the prefix `lu-` is needed: `pongmey luSovbe'lu'bogh`. It also means "unknown names", not "doubtful name matches".

**Matches EN line:** partly, because the fixes, the three files, the use of book text and the updated notes agree, but the Klingon omits the line counts, `data/decisions.json` and the next step.

**Deutsch:** Ich habe den Computertext zum Laufen gebracht und die Fehler behoben. Ich habe drei Laurie-Daten-[teywI'; laut EN: Dateien] erstellt. Ich habe die unbekannten Namen untersucht. Ich habe Wörter aus den Büchern genommen; ich habe keine neuen Wörter hinzugefügt. Ich habe style_notes.md geändert.

**Français:** J'ai fait fonctionner le texte informatique et j'ai corrigé les erreurs. J'ai créé trois [teywI' ; d'après EN : fichiers] de données sur Laurie. J'ai examiné les noms inconnus. J'ai pris des mots dans les livres ; je n'ai pas ajouté de nouveaux mots. J'ai modifié style_notes.md.

**English:** I made the computer text work and fixed the errors. I created three Laurie data [teywI'; per EN: files]. I examined the unknown names. I took words from the books; I did not add new words. I changed style_notes.md.
