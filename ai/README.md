# AI: matching, scoring, summaries

Owners: Rakesh, Haoyu.

- `prompts/prompt_copilot_lancelot.txt`: the prompt Thomas Lancelot currently
  uses with Copilot (kept in its original French). It describes the expected
  result (short, decision-oriented, ranked by probability of success) and
  serves as a reference for the output format of the tool.
- The current scoring (`analyser_projet` in `frontend/app1.py`) is simulated
  by counting keywords. To be replaced.

## Advanced AI Matching Improvements

### Features

- Multilingual semantic matching using Sentence Transformers.
- TF-IDF keyword matching as an alternative.
- Token-aware chunking for long project and funding descriptions.
- Overlapping chunks and normalized mean-pooled embeddings.
- Progressive aviation industry scoring.
- English and French recommendation explanations.
- Separate strengths and weaknesses.
- Semantic, industry and final relevance scores.
- Expired funding exclusion.
- Eligibility and deadline information.

### Hybrid Scoring

For aviation-related projects:

Final score = 0.8 * semantic score + 0.2 * industry score

The industry score awards 20 points per distinct detected
aviation term, capped at 100.

For non-aviation projects, only semantic similarity is used.

### French Recommendations

```python
from ai.summarizer import recommend_funding

results = recommend_funding(
    project_text,
    offers,
    top_k=10,
    language="fr"
)
```

English remains the default language for backward compatibility.
Original funding descriptions are preserved.

### Long Documents

Documents are split according to the embedding model's token
limit, with a default overlap of 20 tokens.
Each decoded chunk is checked against the model limit.

### Automated Testing

```bash
python -m pytest tests/test_ai_matching.py tests/test_ai_scoring.py tests/test_ai_improvements.py -v
```

Local validation: 28 tests passed.

### Limitations

- Eligibility requires manual verification.
- Aviation scoring and similarity thresholds are heuristic.
- Synonymous aviation terms may contribute separately.
- Real-world ranking quality requires further validation.
- French support translates generated explanations, not source documents.

