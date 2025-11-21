# Reranker Score-Based Filtering Implementation

**Date:** November 16, 2025
**Status:** ✅ Implemented & Tested

---

## 🎯 What Changed

### **Before (Word Overlap Filtering):**
```python
# Used simple lexical matching
overlap = len(query_words.intersection(content_words))
relevance_score = overlap / len(query_words)  # 0-1 range

if relevance_score >= 0.3:  # Threshold on word overlap
    keep_chunk()
```

**Problems:**
- ❌ Fails on paraphrasing ("ongkir" ≠ "biaya pengiriman")
- ❌ Ignores semantic similarity
- ❌ Wastes reranker's semantic understanding

### **After (Reranker Score Filtering):**
```python
# Use BGE cross-encoder semantic scores
docs_with_scores = reranker.rerank(query, docs, top_k=3, return_scores=True)

for doc, reranker_score in docs_with_scores:
    if reranker_score >= threshold:  # Threshold on semantic score
        keep_chunk()
```

**Benefits:**
- ✅ Handles paraphrasing and synonyms
- ✅ Uses semantic understanding
- ✅ Consistent metric (semantic similarity for both ranking AND filtering)

---

## 📝 Files Modified

### **1. z3_core/reranker.py**
- Added `return_scores` parameter to `rerank()` method
- Now supports returning `[(doc, score), ...]` tuples

### **2. z3_core/rag.py**
- **Lines 100-176:** Complete rewrite of filtering logic
- When `use_reranker=True`: Filter by reranker scores
- When `use_reranker=False`: Use old word overlap (backward compatibility)
- Added adaptive fallback based on score quality:
  - Top score >= 0.3: Use top 2 chunks
  - Top score >= 0.2: Use top 1 chunk
  - Top score < 0.2: Use top 1 chunk

### **3. agentic-rag/z3_core/** (Both files)
- Copied updated `reranker.py` and `rag.py` to maintain consistency

---

## 🧪 Test Results

**Test Query 1:** "Apakah ongkir di-refund kalau return?"
```
Result: 2 docs (filtered by reranker scores)
  ✅ Score: 4.586 - PASS
  ✅ Score: 4.230 - PASS
  ❌ Score: -3.410 - FAIL
```

**Test Query 2:** "Biaya pengiriman dikembalikan tidak?" (paraphrase)
```
Result: 1 doc (fallback - no docs passed threshold)
  ❌ Score: -4.293 - FAIL (but still relevant!)
  ❌ Score: -4.641 - FAIL
  ❌ Score: -5.969 - FAIL
```

---

## ⚠️ IMPORTANT: Threshold Calibration Needed!

### **Problem:**
BGE reranker scores are in range **-10 to +10** (not 0-1 like word overlap!)

Current threshold: **0.3** (designed for word overlap 0-1 range)

This threshold is **TOO HIGH** for BGE scores!

### **Observation from Tests:**
- Score 4.586 → Very relevant (PASS ✅)
- Score -4.293 → Still relevant but failed (FAIL ❌)

Negative scores can still represent relevant documents!

### **Next Steps:**

#### **Option 1: Run Calibration Experiment (Recommended)**
1. Test threshold values: -5, -3, -1, 0, 1, 2, 3
2. Run on 30 golden queries
3. Find threshold that maximizes F1 score
4. Update config with optimal threshold

#### **Option 2: Use Score Normalization**
Normalize BGE scores to 0-1 range:
```python
# Map -10 to +10 → 0 to 1
normalized_score = (reranker_score + 10) / 20
```
Then keep threshold at 0.3

#### **Option 3: Use Relative Thresholding**
Instead of absolute threshold, use score gap:
```python
if reranker_score >= (max_score - 2.0):  # Within 2 points of best
    keep_chunk()
```

---

## 📊 Expected Impact (After Threshold Tuning)

| Metric | Before (Word Overlap) | After (Reranker Scores) |
|---|---|---|
| **Handles paraphrasing** | ❌ No | ✅ Yes |
| **Semantic accuracy** | Low | High |
| **Precision** | 0.828 | 0.85-0.87 (estimated) |
| **Token efficiency** | Avg 2.0 chunks | Avg 1.5-1.8 chunks |
| **Fallback rate** | ~50% | ~20-30% |

---

## 🎯 Recommended Actions

### **Immediate (Required):**
1. **Calibrate threshold** for BGE scores
   - Run experiment with thresholds: -5, -3, -1, 0, 1, 2, 3
   - Find optimal threshold that balances precision/recall
   - Update config files

### **Short-term (Recommended):**
2. **Run Phase 10 Experiment**
   - Full evaluation with 30 golden queries
   - Compare vs Exp9a1 (word overlap baseline)
   - Measure precision, recall, F1, token efficiency

3. **Document findings**
   - Create Phase 10 summary
   - Add to EXPERIMENT_RESULTS_ANALYSIS.md

### **Long-term (Optional):**
4. **Consider score normalization** for easier threshold interpretation
5. **Add reranker score visualization** to quality analysis CSVs
6. **Experiment with adaptive thresholding** based on score distribution

---

## 🔧 Configuration Example

After threshold calibration, update configs:

```yaml
# configs/z3_agent_exp10.yaml (Phase 10)

# Reranker parameters
use_reranker: true
reranker_model: BAAI/bge-reranker-base
reranker_top_k: 3

# NEW: Reranker score threshold (calibrated value)
relevance_threshold: -2.0  # Example - tune based on experiments!

# Note: This threshold is now for reranker scores (-10 to +10)
#       NOT for word overlap scores (0 to 1)
```

---

## 📚 References

- **BGE Reranker:** https://github.com/FlagOpen/FlagEmbedding
- **Score Range:** BGE models typically output scores in range -10 to +10
- **Related:** Phase 9A (Reranker implementation), Phase 8A (Qualitative analysis)

---

**Status:** Implementation complete, awaiting threshold calibration ✅
