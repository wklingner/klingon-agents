# Klingon glossary for team/ agents

Source: the "Klingon check" lines in translations.md.

## Recurring mistakes (wrong -> right)

### Word order (object - verb - subject)
- `jatlh`: `lab jatlh` -> `jatlh lab`. The subject follows the verb.
- `'e' Walter wuqnIS` -> `'e' wuqnIS Walter`. Same rule.
- `` `A()` je lo' `B()` `` -> `` `B()` lo' `A()` je ``, if A is what does the using. The user comes after `lo'` and `je` stays with it (seen in many entries).
- `val_bpc choHbe'` -> `choHbe' val_bpc`. Before the verb, the noun reads as the object. Clearer (not wrong): `choHmo' cha' tlhegh neH` ("because only 2 lines changed") over `cha' tlhegh neH choHmo'`.
- `X rap Y`, `X rapchugh` -> `rap X Y je`, `rapchugh X`. `rap` ("be the same") takes no object, so what is the same goes after it (seen 4 times; also `` cha' mI' `rap`chugh `` -> `` `rap`chugh cha' mI' ``).
- `step 500 val_bpc 2.263 'oH` -> `2.263 'oH step 500 val_bpc'e'`. "X is Y" is `Y 'oH X'e'`; for a person use `ghaH`: `Laurie ghaH jatlhwI''e'` ("the speaker is Laurie").
- `step Qagh ghaj` -> `Qagh ghajchugh step`. "If a step has an error"; the subject follows the verb.
- `X muj; Y lugh` -> `muj X, 'ej lugh Y`. A verb after a noun turns into an adjective ("the wrong X"), so it is not a sentence. This also applies to a quoted phrase: `` muj `cha' mI' rap`chugh`, 'ej lugh `rapchugh cha' mI'` ``, `` lugh `Laurie ghaH jatlhwI''e'` `` (seen 4 times, 3 of them in glossary-keeper entries).
- `veb mIwDaq` -> `mIw vebDaq`. `veb` follows its noun.
- `wa'DIch De'` -> `De' wa'DIch`. An ordinal follows its noun.
- `teywI' wej`, `Qagh chu' wa'` -> `wej teywI'`, `wa' Qagh chu'`. A counting number goes before the noun (and before its adjective).
- `` 8 neH `replies` `` -> `` 8 `replies` neH ``. `neH` ("only") follows the whole noun phrase, never between number and noun. After a `-chugh` clause it reads as "merely", not "only if".
- `qaStaHvIS X ...` -> `X qaStaHvIS ...`. `qaStaHvIS` ("during") follows its time phrase. For "in file F", use `FDaq`.
- `4 entry chu' vIlaD FDaq` -> `FDaq 4 entry chu' vIlaD`. A `-Daq` place phrase starts the sentence, before the object. Use one `-Daq`: `` `train/sft.py` `RECIPE_KEYS`Daq ``, not two in a row. No `Hoch` in front: `` Hoch `translations.md`Daq `` ("in all of") -> `` `translations.md`Daq ``.
- `poH nI' 'aqroS` -> `poH 'oS nI'`. A verb used as an adjective goes after the whole noun, never between two nouns.
- `jIH Qagh vItu'` -> `Qagh vItu'` or `QaghwIj vItu'` ("my error"). `vI-` already says "I"; a subject pronoun, if used, goes after the verb, never first.

### Verbs and affixes
- `smoke test vIQap` -> `Qap smoke test`. `Qap` takes no object; "I make it work" is `vIQapmoH`.
- `Qaghbe'` -> `Qagh tu'lu'be'`. That is how to say "there are no errors".
- `585 tu'lu'`, `choHbe'lu'`, `tlhegh law' tu'lu'law'` -> `lutu'lu'`, `luchoHbe'lu'`, `lutu'lu'law'`. `-lu'` with a plural object needs `lu-`.
- `21919 step lughojmoH` -> `21919 step ghojmoH`. Without `-lu'`, `lu-` needs a plural subject ("they ... it").
- `1.848 1.737 je De' lo'be'` -> `De' lulo'be'`. A plural subject with a singular object needs `lu-`.
- `'ach 6 'oHpu'` -> `'ach ngugh 6 'oH`. Context or `ngugh` gives past time, not `-pu'`.
- `` ngugh 0.001 'oH paq `rep3`'e' `` -> `` 'ach 0.001 neH 'oH paq `rep3`'e' ``. `ngugh` ("at that time") is only for an earlier value, not for a comparison value. For an earlier run's result, `ngugh` fits better than `'ach` (which is understandable): `` ngugh 1.370 'oH ... `heldout_bpc`'e' ``. `ngugh` is an adverb and can't describe a noun: `` ngugh `run` mI' `` -> `` ghojmeH mIw ngo' mI' `` ("the old run's number").
- `mach law' sample` -> `mach sample` (it is small) or `puS sample` (they are few). `law'` alone is "be many", not "more": `lugh law'` is no comparison. Use the full `X law' Y puS`, or `nIv` ("be better"): `` nIv `B` neH ``.
- `puS mu' ngaS` -> `mu' puS ngaS`. Inside a longer sentence, `puS` follows its noun.
- `` `copy` nI'qu' `` -> `` `copy` tIqqu' ``. `nI'` is long in time; `tIq` is long in size (text, sentence).
- "X is the longest" is `tIq law' Hoch tIq puS X`, a full sentence that takes no `-Daq`. Simpler: `` 4 mu' ngaS `copy` tIqqu' `` ("the very long copy has 4 words").
- `sample taghDaq`, `sample tagh yIchoH` -> `` `sample` tlhegh wa'DIchDaq `` ("in the sample's first line"), `` `sample` tlhegh wa'DIch yIchoH ``; for the prompt text, `` `sample` taghmeH ghItlh yIchoH ``. `tagh` is only the verb "begin" (noun `tagh` = "lung"), never "the start". Don't use `bI'reS`: the translator can't confirm it.
- `` `--them` lo'DI' `` (no subject) -> `` `--them` lo'lu'DI' `` ("when `--them` is used"). The first is understandable; the second is clearer.
- `wI-` with a plural object -> `DI-`. "We ... them".
- Clearer (not wrong): `` ghIq `sft` veb vIlo' `` over `` `sft` veb vIlo' `` for a plan. Verbs have no tense; `ghIq` ("then") shows it is still to come. `ghIq` is never "after": `` ... tIghItlh `muj` ghIq `` -> `` `muj` DaghItlhDI', ghIq ... yIghItlh `` ("when you write `muj`, then write ...").
- `yIlo'Qo'`, `yInuD`, `X Y je yIghItlh` with several objects -> `tIlo'Qo'`, `tInuD`, `tIghItlh`. Plural object of an imperative takes `tI-`. But `X Y ghap` ("X or Y") is one thing: `yIghItlh`.
- `lo'ta'pu'` -> `lo'ta'`. Only one aspect suffix.
- `vIghojmoHbe'qa'` -> `vIghojqa'moHbe'`. `-qa'` comes before `-moH`.
- `lab Daq` -> `labDaq`. `-Daq` is attached to a noun and never stands alone.
- `wej ... tu'lu'be'mo'` -> `wej ... tu'lu'mo'`; `wej ... yIchoHQo'` -> `wej ... yIchoH` ("don't change it yet"). `wej` already means "not yet", so no `-be'` or `-Qo'` with it. Plain "don't change it": `yIchoHQo'` without `wej`. (Seen 3 times.)
- `'ach rarbe' mu'tlheghmey` -> `'ach mu'tlheghmey lurarlu'be'`. `rar` ("connect") takes an object; "are not connected" is passive `-lu'`, with `lu-` for the plural.

### Numbers
- `6000 mIwmey` -> `6000 mIw`. No `-mey` after a number.
- `Laurie mu'tlheghmey 518` -> `518 Laurie mu'tlhegh`. The count goes first.
- `wej entry`, `` `CHAPTER` tlhegh wej `` -> `3 entry`, `` 3 `CHAPTER` tlhegh ``. `wej` also means "not yet", so write the digit, before the noun. "Not yet" `wej` starts the sentence. (Seen 3 times; `` `sample`Daq 3 `CHAPTER` tlhegh ``.)
- `` `wej` mu' ``, `` `CHAPTER` mu' `` -> `` mu' `wej` ``, `` mu' `CHAPTER` ``. "The word X" puts `mu'` first; X before `mu'` counts or describes it.
- `4 logh` -> `4logh`. "4 times" is a suffix; `logh` alone is "space".
- Clearer (not wrong): `` 10 `replies` tu'lu', 'ach 8 `replies` neH vIjuv `` over `` 8 `replies` neH vIjuv `` followed by `` 10 `replies`Daq ... ``. The grammar of both is fine, but the counts must match; say total and scored apart.

### Wrong words
- `ok` -> `Qapchu' Hoch`. `ok` is not Klingon.
- `wuq'nIS` -> `wuqnIS`. `wuq'` is "have a headache"; `wuq` is "decide".
- `ngoDmey vIchoHbe'` -> `ngoq vIchoHbe'`. `ngoD` is "fact"; `ngoq` is "code".
- `'aghmoH` -> `'ang`. "Show".
- `qawHaq Hab` -> `yapbe' qawHaq`. `Hab` is "be smooth", not "run out".
- `mem` -> `qawHaq`. Computer memory.
- `Degh` -> `quotation mark`. `Degh` is "insignia".
- `ghorgh ... rInDI'` -> `rInDI'`. `ghorgh` only asks "when?"; `-DI'` already says "when".
- `step ngoQ` -> `step buSHa'`. `ngoQ` is the noun "goal"; "ignore" is `buSHa'`.
- `waH` -> `tob` (test) or `vIQapmoH` (run code). The translator can't confirm `waH`.
- `tob chu'` ("a new test") -> `tobmeH ngoq chu'`. `tob` is only a verb ("prove, test"), never the noun "a test".
- `waHmeH 'ay'mey` -> `tobmeH 'ay'`. For held-out test sections.
- `'aqroS`, `bertlham` -> don't use. The translator can't confirm them. For "only the last part of F": `` F 'ay' Qav neH ``.
- `` vaj rap cha' `file` `` / `` cha' `run` `` -> `` vaj rap cha' `heldout_bpc` ``. Name what is the same (the values), not the files or runs (seen 3 times). `rap` means exactly the same: for 1.351 vs 1.355, give both numbers and say `mach choHvam` ("this change is small").
- `` rapbe' `model` `` ("the model is different") -> `` choHbe' `model` `` for "the model did not change".
- `Ha'DIbaH tlhegh` -> leave it out. `Ha'DIbaH` is "animal, meat", not a heading like "summary".
- `cha' X 'oH Y'e'` for "because" -> `X 'oHmo' Y'e'`. `cha'` is "two" or "display"; "because" is `-mo'`.
- `rut` is "sometimes". It is a weak reason ("it sometimes answers, so we don't need X"); if you mean "often" or "usually", rewrite the sentence.
- Reasons: before `vaj`, give the real reason, not a nearby number (`` latlh jatlhwI' pong lo'be' `model` mu'tlheghmey, vaj ... ``, not "bpc is better, so ..."; seen 3 times). E.g. `` choHmo' tobmeH 'ay' Qav, `book_bpc` yIjuvQo' ``. When you ask someone to check something, say why it is a problem. A condition should name every fault, joined with `qoj` ("or"): `` "Father" jatlhchugh `model` qoj "Laurie" jatlhchugh `model` ``.
- `` "often" DaQIjchugh `` -> `` "often" DaneHchugh ``. `QIj` is "explain", not "mean" (seen twice).
- Saying what a word means: not `` "X" 'oH `X`'e' `` (says nothing), but `` "animal" 'oH mu' `Ha'DIbaH`'e' ``.

## Terms

### Klingon
| English | Klingon |
|---|---|
| computer | `De'wI'` |
| data | `De'` |
| code | `ngoq` |
| memory | `qawHaq` |
| error | `Qagh` |
| training run | `ghojmeH mIw` |
| to train (a model) | `ghojmoH` |
| to test | `tob` |
| to measure | `juv` |
| to examine | `nuD` |
| to read | `laD` |
| to choose | `wIv` |
| to add / remove / change | `chel` / `teq` / `choH` |
| to fix (an error) | `tI'` (`Qagh vItI'`, not `Qagh vIchoH`) |
| to show | `'ang` |
| book | `paq` |
| word / sentence / line | `mu'` / `mu'tlhegh` / `tlhegh` |
| number | `mI'` |
| name / speaker | `pong` / `jatlhwI'` |

### Keep the English term in backticks
`model`, `step`, `train` (the lab command), `sft`, `pretrain`, `eval`,
`loss`, `bpc`, `checkpoint`, `dataset`, `GPU`, `sample`, `smoke test`,
`logs`, `lab`, `gate`, `bytes`, `file`, `corpus`, `copy`, `entry`,
`quotation mark`, `forgery`, `dapt`, `heldout_bpc`, `distinct-2`, `run`,
`decode`, `default`, `section`, `samples`, `replies`, `window`, `leak`,
`lr`, `GitHub`, `sha256`

- `lab` in backticks matters: bare `lab` is a Klingon verb ("transmit data").
- `file`: agents have written `teywI'`, but the translator can't confirm it.

## Rule
No canon word, or not sure of it: use the English term in backticks. Never invent one.
Glossary keepers: if a check only says "understandable" or "clearer", list it as "Clearer (not wrong)", not as `muj`. Count every entry added since your last turn, including ones above your last check.
Start the reply with its first Klingon sentence: no English line such as "Here is the Klingon reply:" before it.
