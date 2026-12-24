CREATE TABLE public.adaptiverag_demo_sources (
 id text PRIMARY KEY, title text NOT NULL CHECK (char_length(title) BETWEEN 1 AND 100),
 content text NOT NULL CHECK (char_length(content) BETWEEN 1 AND 8000)
);
ALTER TABLE public.adaptiverag_demo_sources ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON public.adaptiverag_demo_sources FROM PUBLIC, anon, authenticated, service_role;
GRANT SELECT ON public.adaptiverag_demo_sources TO anon,authenticated;
CREATE POLICY public_demo_read ON public.adaptiverag_demo_sources FOR SELECT TO anon,authenticated USING (true);
INSERT INTO public.adaptiverag_demo_sources(id,title,content) VALUES
('policy-a','Sample research policy','This is a fictional policy for the public demonstration.\nResearch documents are retained for 30 days after a project ends.\nOnly authorized research team members may access private documents.\nEvery factual response should include a traceable source citation.'),
('policy-b','Sample evaluation protocol','This is a fictional evaluation protocol.\nThe baseline uses lexical retrieval. The proposed adaptive pipeline uses hybrid search and verification.\nMeasure document recall, precision and latency on a held-out question set.\nDo not report benchmark results until actual experiments have been run.');
