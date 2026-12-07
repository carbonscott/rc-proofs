from playwright.sync_api import sync_playwright
row = "() => Array.from(document.querySelectorAll('#player .ap-line')).map(l => l.textContent.trimEnd())"
with sync_playwright() as p:
    br = p.chromium.launch()
    res = []
    for m in range(12):
        pg = br.new_page(viewport={'width': 1280, 'height': 900}); errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.goto('file:///tmp/claude-1000/s/622345803007/scratchpad/proof/page/index.html'); pg.wait_for_timeout(1000)
        pg.locator(f'[data-marker="{m}"]').click(); pg.wait_for_timeout(1800)
        rows = pg.evaluate(row); t = pg.evaluate("() => window.__player.getCurrentTime()")
        res.append((m, round(t, 1), sum(1 for r in rows if len(r.strip()) > 6), errs))
        if m in (2, 6): pg.locator('.term').screenshot(path=f'check/final-player-ch{m}.png')
        pg.close()
    for r in res: print('chapter', r[0], 'time', r[1], 'rows with text', r[2], 'errors', r[3])
    br.close()
