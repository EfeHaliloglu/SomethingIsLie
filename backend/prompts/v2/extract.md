Read the Wikipedia article below and extract up to {max_facts} candidate facts for the game.

A good candidate fact is:
- surprising or delightful to a general {audience} audience, yet checkable;
- self-contained (understandable without the article);
- precise (contains a concrete number, date, place, person, superlative or cause that could be subtly changed);
- inside the allowed domains and outside the forbidden topics.

For every fact give `quote_pieces`: one to three passages copied **character for character** from the article text that together prove the fact. Each piece must be at least 25 characters. Do not paraphrase, fix typos or join sentences inside a piece. A fact whose proof is not verbatim in the article will be thrown away automatically.

Rate `surprise` from 1 (boring) to 5 (wow). Set `category` to one of: doga, uzay, bilim, cografya, tarih, icat, dil, sanat. Set `forbidden` to true if the fact touches any forbidden topic.

Article title: {title}

<article>
{text}
</article>
