from backend.config import ROOT

def test_phase1_layout_and_providers():
    src=ROOT/'frontend-next/src'
    for path in ('app/Providers.tsx','app/ErrorBoundary.tsx','app/ThemeProvider.tsx','components/layout/Layout.tsx','components/ui/Primitives.tsx','features/workspace/PrivateBoundary.tsx','features/documents/Documents.tsx','features/history/History.tsx','types/domain.ts','styles/tokens.css'):
        assert (src/path).is_file(),path
    assert "'/api/v1'" in (ROOT/'frontend-next/vite.config.ts').read_text()

def test_existing_website_loads_foundation_assets():
    assert '/assets/foundation.css' in (ROOT/'frontend/index.html').read_text()
    assert (ROOT/'frontend/foundation.css').is_file()
