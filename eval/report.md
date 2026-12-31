# Evaluation report

One row per run, newest last. Never delete earlier rows. Column definitions:
`eval/score.py`; scores (1-5): `eval/rubric.md`.

| date | run | step | n | copy (mean / max / >=8) | distinct-2 | length (x Laurie) | heldout bpc | sense | answers | voice |
|---|---|---|---|---|---|---|---|---|---|---|
| 2026-12-28 | runs/sft (enwik8 pretrain, baseline) | 50 | 0 | n/a | n/a | n/a | 1.737 (from log.md) | n/a: no sample file | n/a | n/a |
| 2026-12-28 | pretrain (fiction, 30.20M) | 500 | 1 sample, 46 words | longest run 3 | 1.000 | n/a | val 1.848 (not heldout) | n/a: prose | n/a | n/a |
| 2026-12-28 | pretrain (fiction, 30.20M) | 1000 | 1 sample, 50 words | longest run 4 | 0.980 | n/a | val 1.663 (not heldout) | n/a: prose | n/a | n/a |
| 2026-12-28 | pretrain (fiction, 30.20M) | 1500 | 1 sample, 45 words | longest run 4 | 1.000 | n/a | val 1.605 (not heldout) | n/a: prose | n/a | n/a |
| 2026-12-29 | pretrain (fiction, 30.20M) | 2000 | 1 sample, 50 words | longest run 4 | 1.000 | n/a | val 1.553 (not heldout) | n/a: prose | n/a | n/a |
| 2026-12-29 | pretrain (fiction, 30.20M) | 2500 | 1 sample, 48 words | longest run 3 | 1.000 | n/a | val 1.516 (not heldout) | n/a: prose | n/a | n/a |
| 2026-12-29 | pretrain (fiction, 30.20M) | 3000 | 1 sample, 44 words | longest run 4 | 0.953 | n/a | val 1.500 (not heldout) | n/a: prose | n/a | n/a |
| 2026-12-29 | pretrain (fiction, 30.20M) | 5500 | 1 sample, 44 words | longest run 3 | 1.000 | n/a | val 1.424 (not heldout) | n/a: prose | n/a | n/a |
| 2026-12-29 | pretrain (fiction, 30.20M) | 6500 | 1 sample, 48 words | longest run 3 | 0.957 | n/a | val 1.402 (not heldout) | n/a: prose | n/a | n/a |
| 2026-12-29 | pretrain (fiction, 30.20M) | 7000 | 1 sample, 48 words | longest run 4 | 0.957 | n/a | val 1.393 (not heldout) | n/a: prose | n/a | n/a |
| 2026-12-29 | pretrain (fiction, 30.20M) | 7500 | 1 sample, 46 words | longest run 3 | 0.978 | n/a | val 1.387 (not heldout) | n/a: prose | n/a | n/a |
| 2026-12-29 | pretrain (fiction, 30.20M) | 8000 | 1 sample, 50 words | longest run 4 | 1.000 | n/a | val 1.377 (not heldout) | n/a: prose | n/a | n/a |
| 2026-12-29 | pretrain (fiction, 30.20M) | 9000 | 1 sample, 47 words | longest run 4 | 0.978 | n/a | val 1.362 (not heldout) | n/a: prose | n/a | n/a |
| 2026-12-29 | pretrain (fiction, 30.20M) | 10000 | 1 sample, 51 words | longest run 4 | 1.000 | n/a | val 1.355 (not heldout) | n/a: prose | n/a | n/a |
| 2026-12-30 | pretrain (fiction, 30.20M) | 11000 | 1 sample, 45 words | longest run 3 | 1.000 | n/a | val 1.337 (not heldout) | n/a: prose | n/a | n/a |
| 2026-12-30 | pretrain (fiction, 30.20M) | 12000 | 1 sample, 39 words (11500 skipped) | longest run 2 | 0.658 | n/a | val 1.329 (not heldout) | n/a: prose | n/a | n/a |
| 2026-12-30 | sft-enwik8 (old enwik8 model, SFT baseline; `eval/samples/sft-50.txt`) | 50 | 6 | 3.0 / 4 / 0 | 0.991 | 0.64 | 1.737 | 2.2: one clean short line, the rest phrases that do not join | 1.5: at most echoes a word ("March", "shore" after "at sea") | 1.8: first person, but "films", "freely soul"; no marks of his voice |
| 2026-12-30 | pretrain (fiction, 30.20M) | 13000 | 1 sample, 49 words (12500 skipped) | longest run 2 | 0.979 | n/a | val 1.314 (not heldout) | n/a: prose | n/a | n/a |
| 2026-12-30 | pretrain (fiction, 30.20M) | 13500 | 1 sample, 41 words | longest run 3 | 0.625 | n/a | val 1.314 (not heldout) | n/a: prose | n/a | n/a |
| 2026-12-30 | pretrain (fiction, 30.20M) | 14000 | 1 sample, 40 words | longest run 3 | 0.923 | n/a | val 1.310 (not heldout) | n/a: prose | n/a | n/a |
| 2026-12-30 | pretrain (fiction, 30.20M) | 15000 | 1 sample, 41 words | longest run 2 | 0.825 | n/a | val 1.298 (not heldout) | n/a: prose | n/a | n/a |
| 2026-12-30 | pretrain (fiction, 30.20M) | 16000 | 1 sample, 43 words (15500 skipped) | longest run 3 | 1.000 | n/a | val 1.293 (not heldout) | n/a: prose | n/a | n/a |
| 2026-12-30 | pretrain (fiction, 30.20M) | 17000 | 1 sample, 43 words (16500 skipped) | longest run 4 | 0.976 | n/a | val 1.283 (not heldout) | n/a: prose | n/a | n/a |
| 2026-12-30 | pretrain (fiction, 30.20M) | 18000 | 1 sample, 45 words (17500 skipped) | longest run 3 | 0.909 | n/a | val 1.277 (not heldout) | n/a: prose | n/a | n/a |
| 2026-12-30 | pretrain (fiction, 30.20M) | 19000 | 1 sample, 46 words (18500 skipped) | longest run 3 | 1.000 | n/a | val 1.273 (not heldout) | n/a: prose | n/a | n/a |
| 2026-12-30 | pretrain (fiction, 30.20M) | 20000 | 1 sample, 45 words (19500 skipped) | longest run 3 | 1.000 | n/a | val 1.271 (not heldout) | n/a: prose | n/a | n/a |
| 2026-12-30 | pretrain (fiction, 30.20M) | 21000 | 1 sample, 42 words (20500 skipped) | longest run 2 | 0.585 | n/a | val 1.267 (not heldout) | n/a: prose | n/a | n/a |
| 2026-12-30 | pretrain (fiction, 30.20M, final) | 21919 | 2 prose-prompted samples, 57 + 500 words (21500 skipped) | longest run 5 / 5 | 0.929 / 0.868 | n/a | val 1.266 (from log.md; `logs` now shows only sft.log) | n/a: prose | n/a | n/a |
| 2026-12-30 | sft-fiction (fiction 21919 init, DAPT on laurie_pretrain.txt; `eval/samples/sft-fiction-45.txt`, section `decode T=0.7 top_p=0.95`) | 45 (best) | 3 | 4.7 / 6 / 0 | 0.923 | 1.74 | 1.370 | 3.7: all parse; long replies drift and contradict ("like you better than anybody" ... "don't care a farthing for you") | n/a: samples file holds no prompts | 3.0: "brother to you", "good fellow", "farthing" sound like him, but "Mamma ... as good as the girls" is a March girl |
| 2026-12-30 | sft-scenes (fiction 21919 init, DAPT on laurie_scenes.txt; `eval/samples/sft-scenes-40.txt`, section `decode T=0.8 top_p=0.95`, the only full section `samples` shows) | 40 (best) | 8 | 3.8 / 5 / 0 | 0.925 | 1.03 | 1.373 | 3.0: short replies parse; long ones drift (British Museum, "Laurie's right" about himself) | 2.2: only "She's a face to be spoke of" takes up the prompt; flirting -> "a shilling" | 2.5: first person, but county gentlemen / Mr. Froggatt read as Trollope, few of his marks |
| 2026-12-31 | sft-scenes, decode rerun (same model as row above; `eval/samples/sft-scenes-40-b24.txt`, section `decode T=0.6 top_p=0.95 block=24`, the last full section `samples` shows) | 40 (best) | 8 | 4.5 / 6 / 0 | 0.823 | 1.27 | 1.373 | 3.0: short replies parse; long ones drift, and "when I was a boy I did not know I was a boy" | 2.4: flirting -> "make this little play of myself?" takes it up; Aunt March, vacation study get no answer | 2.8: "make a fool of me", "all that sort of thing" are his; "I did not" is stiffer than his contractions |
| 2026-12-31 | sft-exchanges (fiction 21919 init, DAPT on data/exchanges.txt; `eval/samples/sft-exchanges-20.txt`, section `decode T=0.7 top_p=0.95`, the last section) | 20 (best) | 8 | 4.8 / 5 / 0 | 0.935 | 0.86 | 1.355 | 2.5: short replies parse; the 87-word one drifts to baronets and per cent.; "I will go and see Laurie" about himself | 2.2: Aunt March "so cross" and flirting echo the prompt words but don't answer; vacation study gets no answer | 2.2: "I'll manage it all" is his; calls the speaker "Father", talks of himself in third person |
| 2026-12-31 | sft-alcott (fiction 21919 init, DAPT on data/raw/alcott_books.txt; `eval/samples/sft-alcott-35.txt`, section `decode T=0.7 top_p=0.95`, the last section) | 35 (best) | 8 | 4.5 / 6 / 0 | 0.917 | 1.08 | 1.351 | 3.1: short replies parse ("What do you want?"); the 89-word one drifts to supper and a window | 2.0: Aunt March "cross" -> "angry with me" is on topic; flirting and Amy get unrelated replies | 2.6: "make a fool of me", "I don't see why" are his; "his excuses", "my little boy" are not |
| 2026-12-31 | sft-mix (fiction 21919 init, DAPT on data/raw/laurie_mix.txt; `eval/samples/sft-mix-20.txt`, section `decode T=0.7 top_p=0.95`, the last section) | 20 (best) | 8 | 4.1 / 5 / 0 | 0.926 | 1.09 | 1.360 | 2.8: short replies parse ("Where's the old gentleman?"); the 82-word one drifts to wills and secrets; "Beth was a very good fellow" | 1.9: "all at sea" -> "we'll ... help you" answers; vacation study is echoed back ("Do you study at library?"), Aunt March and flirting get no answer | 2.5: "Good night, dear", "I'm going to tell you all about it" fit; no "Father" and no third-person Laurie in any of the 10 replies |
| 2026-12-31 | sft-mix-lr1e-5 (same as sft-mix but `--lr 1e-5`; `eval/samples/sft-mix-lr1e5-10.txt`, the only SFT block, no decode header, so the temperature is unknown) | 10 (best) | 11 | 4.5 / 6 / 0 | 0.843 | 1.20 | 1.364 | 2.4: short replies parse; "I'm not a bit stupid but I am", "silent and silent story of the burial" | 1.6: none of the 7 Them prompts gets an answer ("May I ask you a question, dear?" -> "You are a tradesman"; plans -> "Yes, sir.\"") | 2.3: "I'm a good fellow", "a little scrape" are his; "Yes, sir.", a leaked "Laurie: My dear Mark" are not |

## Best and worst samples

No SFT replies saved yet.

Pretrain, step 5500 (`eval/samples/fiction-5500.txt`; one sample; the most coherent pretrain sample so far, by eye):

> aptain Aylmer Crochet had been obliged to see Mr. Tarrant again before the return of his own grievance, having prompted much to receive him a message from the difficulty of the conversation which had discreetly entered the gate to himself, in the affair wh

Least coherent so far, by eye: step 4000 (in the same file; not scored), mostly garbled capital headings:

> MOR THE MIRST TRECT VII. WHICH THE CHOMAND I ONG A SCEPICHAPTER LIII. IN HORES LIGHT VII. ROWITH MR. II.

Worst by eye so far: step 6000 (`eval/samples/fiction-6500.txt`; not scored), only chapter headings:

> HAPTER XXVI. CHAPTER XXIV. CHAPTER XXXI. CHAPTER III. CHAPTER XIX. CHAPTER XXI. CHAPTER XXXIII. THE THE WILL CAN XXII.

Pretrain, step 500 (`eval/samples/fiction-500.txt`; only one sample, so no best or worst):

> Mr. Channell was not previous, and what it was the attemptation, and something excuse to the gate, one of the angels, with the part, and life the little especially and the first held best.

Pretrain, step 1000 (`eval/samples/fiction-1000.txt`; one sample):

> HAPTER THE. A. Chapte REINET N. WIS VIIII. Of IS OND TONE PERRDEAR ON MRIOF. Spending a strong trifle in LEngland, or from my own thorough house on my interest with my inside it in a dresses, which I like it I will write in a horse--and whether something

Pretrain, step 1500 (`eval/samples/fiction-1500.txt`; one sample):

> I MLIOT XXXV. TEAPT XXXV The point was devisted at Jane. The remark of Europe, Mr. Sanderson and Mr. Thorne, Mr. Palliser's family was a little single friend Agnes. The lady was taught for the presence of the property of Mrs. Martindale looked

Pretrain, step 2000 (`eval/samples/fiction-2000.txt`; one sample):

> HAPTER XXIX. A Nun in Castle Indians and Archbishop Pagan, Come, and John Court, and Voices in Charlesby. A horrid man, with my readers, shall I go to bed together by the old way of July Fothering there such things as the heart of me in the Park. I return

Pretrain, step 2500 (`eval/samples/fiction-2500.txt`; one sample):

> HAPTER III HORrow and Isabel, my countenance was violetted at her own cards, and the railroad in her green street was leading her figure to the little ground. After sudden the relation of the two ladies with neglect for her to be cleared in front of in a

Pretrain, step 3000 (`eval/samples/fiction-3000.txt`; one sample):

> atherine, the young man, with an application of the dreadful critical man, was at some possible interview with some great tongue of the family company, to a moment, a firm inducement to present the interview with her. Her brother was introduced to her rela

Pretrain, step 7000 (`eval/samples/fiction-7000.txt`; one sample; heading, then period-style prose):

> ONTAN IV. MISS PUBLEY'S HOWE In the first place of these life was the most important period of such dealings as the readers of the world. The Arrival of the Almaniac Lane esteems the chief man of the County his fortunes and most personal fears.

Pretrain, step 9000 (`eval/samples/fiction-9000.txt`; one sample; three heading lines, then loose prose; 8500 skipped):

> Chapter XXVII. What a little advantage I am to avoid to tell Clair, Mr. Nogo Stokes departed, Mr. Notice the attention of the newspaper in which the Royal Night was set at the Royal College.

Pretrain, step 10000 (`eval/samples/fiction-10000.txt`; one sample; one heading line, then one long period sentence; 9500 skipped):

> And not at all after his friend Philip was seated in England for the Presence of the Protestant, who was as young as a ruler in common windows, and who had made so proper a particular pillar of life which had been pretty in a day or two.

Pretrain, step 11000 (`eval/samples/fiction-11000.txt`; one sample; almost all chapter headings, like step 6000; 10500 skipped, also mostly headings):

> CHAPTER XI. THE HISPARY OF THE MANIOTHER FROM THE DEATH THIRTY-EIGHT. CHAPTER XXIII. CHAPTER XVI. CHAPTER XLIV. AN AND HOW CHAPTER XL. ETHE HEARD

Pretrain, step 12000 (`eval/samples/fiction-12000.txt`; one sample; only chapter headings, a loop; 11500 skipped, also a heading loop; worst pretrain sample by distinct-2):

> hapter XXVIII Book I Chapter III. Chapter XVII Busy XI. Chapter XII. Chapter XVIII. Chapter XXIV. She XVIII. Chapter XXIV. Chapter XXIV.

Pretrain, step 13000 (`eval/samples/fiction-13000.txt`; one sample; still mostly invented chapter titles, one prose fragment; 12500 skipped, also headings):

> CHAPTER VIII When a farmer passes the Piccadilly Croce Secundra XIV THE LILL ASTANCE IS THE SCORRAL AND THE GORGE XV.

SFT baseline sft-enwik8, step 50 (`eval/samples/sft-50.txt`, section `best step 50`, 6 replies). Best (the only line that parses):

> Laurie: I'll be useful for you.

Worst (word salad with a modern word; his real line there is "How is the little dear?"):

> Laurie: He's not standing anywhere in his hand, with the sake of his began to be so such a fellow, for he'll be ready to please a set of sorts of films about company people.

Pretrain, step 13500 (`eval/samples/fiction-13500.txt`; one sample; a loop of chapter headings and "CONTENTS", lowest pretrain distinct-2 so far):

> Chapter III. Chapter IV. CONTENTS. CHAPTER I. CHAPTER IV. CHAPTER IV. CHAPTER IV. CHAPTER IX. CHAPTER XVIII. CHAPTER II. CHAPTER IV.

Pretrain, step 14000 (`eval/samples/fiction-14000.txt`; one sample; one heading, then a run-on title-like line of capitalised nouns, with "Church" repeated):

> Christended At the Morning Priory of Matching Church, Church and Chapman at Dealing Churchyard on the Golden Alps in Saturdays and Church Church Conservatism and Church Conservatives Chronicles the consequences of the Art of the Church

Pretrain, step 15000 (`eval/samples/fiction-15000.txt`; one sample; repeated "CHAPTER III" headings, then the first prose-like clause in several steps, with names from Coningsby):

> Coningsby President of Beauchamp Huntingdon Harden in the auspices of Lord Monmouth, But with this handsome medical workmen on the b

Pretrain, step 16000 (`eval/samples/fiction-16000.txt`; one sample; two headings, then a run-on bibliographic line like a catalogue or notes page, no story prose; 15500 skipped):

> English Letters are destroyed by J. S. 18mo notes, beginning in public: Christopher in the mess-chapter communicated a new set to be found

Pretrain, step 17000 (`eval/samples/fiction-17000.txt`; one sample; one heading, then the most sentence-like prose so far, with character names from other novels (Mrs. Jervis, Phillis); 16500 skipped):

> The Life of the Daughter of All Infinite English filled Mrs. Jervis and Phillis with the same constitution, the most demonstrative and very modest predecessor of all the people that ever went abroad.

Pretrain, step 19000 (`eval/samples/fiction-19000.txt`; one sample; one heading, then a long period-style sentence with invented names; 18500 skipped, mostly headings):

> The Folks who managed it to succeed the Good Neverbends and the Warrens as they draw their London home to the Shadows of Olympus, and perhaps even the Holidays who had a great many excellent compliments and delicacies in the city of British

Pretrain, step 20000 (`eval/samples/fiction-20000.txt`; one sample; three headings, then a long run-on sentence mixing Bleak House names (Boythorn) with nonsense clauses; 19500 skipped):

> Where do we welcome at Little Boythorn, where I please lessons with him, and where passengers to Confirmation start in the Colonel's ship, the dead man reads the vestibule of his mind.

Pretrain, step 21000 (`eval/samples/fiction-21000.txt`; one sample; only a loop of "Chapter II/IV/XV..." headings, no prose; 20500 skipped):

> Captain Chapter II. Chapter II. Chapter IV. Chapter IV. Chapter IIV. Chapter IV. Chapter V. Chapter IV. Chapter IIV.

Pretrain, step 21919, final model (`eval/samples/fiction-21919.txt`, section `step 21919 long 2500 bytes, prompt val[10000:10512]`; first prose-prompted sample: grammatical Trollope-like narration with dialogue, but the plot does not hold together; 21500 skipped):

> "I am sorry for it, my dear, for your sake." And she had also of course made her love beautiful, and would not say such a word as that. He had never heard of it.

Worst in the same model: the old "hapter" prompt (section `step 21919`) still gives headings and name lists:

> Recommended to Cousin Henry Going Cousin Henry Thoroughbung, Two Henry Major and Mr Rokesmith from the White Hart LIII

SFT sft-fiction, step 45 (`eval/samples/sft-fiction-45.txt`). Best (section `decode T=0.7 top_p=0.95`; his Jo-as-sister theme, in his voice):

> Laurie: My darling, you don't think I'm going to be a brother to you? You're a good fellow, and I like you better than anybody.

Worst (section `decode T=0.5 top_p=0.95`, distinct-2 0.651; a loop that contradicts itself):

> Laurie: I don't want to see anyone, but I don't want to see you. I don't want to be here at all, but I'm sure I want to see you again, and I don't want to see you again.

SFT sft-scenes, step 40 (`eval/samples/sft-scenes-40.txt`, section `decode T=0.8 top_p=0.95`; first run with `Them:` prompts). Best (on the topic: Them says Amy "does it very prettily"):

> Them: Yes, she does it very prettily, and never seems to go too far. ...
> Laurie: She's a face to be spoke of, and a handsome face. Not that I know, but her features are a look of malevolence.

Worst (Them: "Mother doesn't approve of flirting even in fun, and you do flirt desperately, Teddy."; no link to the prompt):

> Laurie: Not to give you a shilling, or a sixpence a shilling more, so don't accept the remembrance.

SFT sft-scenes decode rerun, step 40 (`eval/samples/sft-scenes-40-b24.txt`, section `decode T=0.6 top_p=0.95 block=24`). Best (Them: "Mother doesn't approve of flirting even in fun, and you do flirt desperately, Teddy."; picks up "play"):

> Laurie: Do you really think I'm going to make this little play of myself? Do you really think I can have it in my head to do it again that I am so very much interested in the thing?

Worst (Them: "But it's dull at Aunt March's, and she is so cross."; 91 words, no link, cut off):

> Laurie: I saw it so long ago, and I saw it was the same story. The way is going on with the last sentence, the whole affair is in my head. I had got to the season, ...

SFT sft-exchanges, step 20 (`eval/samples/sft-exchanges-20.txt`, section `decode T=0.7 top_p=0.95`). Best (Them: "But it's dull at Aunt March's, and she is so cross."; on topic, his "I'll manage it all"):

> Laurie: She's so cross. I wonder what is the matter with her? I shall be all right, I'll manage it all.

Worst (Them: "What a trying world it is! ... I'm all at sea."; 87 words, calls Jo "Father", drifts to money, cut off):

> Laurie: You are not so bad, Father, as that girl who has three or four and thirty thousand a year, ... There is a letter about five hundred and twenty-five per cent. and we shall be less willing to see you again. If you are a baronet, and

SFT sft-alcott, step 35 (`eval/samples/sft-alcott-35.txt`, section `decode T=0.7 top_p=0.95`). Best (Them: "But it's dull at Aunt March's, and she is so cross."; on topic, first person):

> Laurie: I don't believe she'll care for me that I'm afraid of her. She doesn't forget that she is angry with me, and I hate to show her how to teach her.

Worst (Them: "Mother doesn't approve of flirting even in fun, and you do flirt desperately, Teddy."; no link, drifts to a third "him"):

> Laurie: I'm happy about his excuses and his experiences, and therefore I can hardly trust him in the least, for I always see him and hear him say he likes to see me at once.

SFT sft-mix, step 20 (`eval/samples/sft-mix-20.txt`, section `decode T=0.7 top_p=0.95`). Best (Them: "What a trying world it is! ... so I'm all at sea."; offers help, his "Good night, dear"):

> Laurie: We'll go on and help you alone, while we are in the street, for we haven't got hold of you so long, and we must have a moment to think about it. Good night, dear.

Worst (Them: "Do you study in vacation time?"; echoes the question back):

> Laurie: Do you study at library?

SFT sft-mix-lr1e-5, step 10 (`eval/samples/sft-mix-lr1e5-10.txt`, the one headerless SFT block). Best (no Them line; first person, his "scrape" and "good fellow"):

> Laurie: Well, I'm not a lady, and we may have a little scrape. I am a good fellow, but I'm not a bit stupid but I am.

Worst (Them: "What are you going to do with yourselves after you get settled?"; no answer, calls Amy "sir"):

> Laurie: Yes, sir."
