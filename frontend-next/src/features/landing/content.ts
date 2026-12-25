export const features = [
  {title:'Find the signal.', body:'Search actual source passages, even without a language model.'},
  {title:'Inspect every claim.', body:'In local AI mode, assess retrieved support and keep citations visible.'},
  {title:'A library that stays yours.', body:'Upload PDF, DOCX and TXT files and track indexing.'},
  {title:'See where sources differ.', body:'Compare documents and inspect the original context.'},
  {title:'Adapt the retrieval.', body:'Configure local models for hybrid retrieval, reranking and bounded recovery.'},
  {title:'Measure, don’t assume.', body:'Evaluate A–D configurations using labeled questions. No fabricated metrics.'},
] as const;
export const faq = [
  ['Can I use AdaptiveRAG without an AI model?', 'Yes. Default evidence search retrieves relevant passages without LLM generation.'],
  ['Which files can I upload?', 'PDF, DOCX and UTF-8 TXT. OCR for scanned PDFs is not enabled.'],
  ['What does verified mean?', 'The verifier found support in retrieved passages. It is not a guarantee of truth.'],
  ['Where does my data go?', 'The configured local database and private file directory. External inference is not enabled by default.'],
  ['Can I deploy this publicly?', 'Public deployment requires additional security, capacity and privacy validation.'],
] as const;
