// Hľadanie počas písania: stiahne tú istú stránku s novým ?q= a vymení
// výsledky a filter. Bez JavaScriptu funguje formulár ako doteraz.
(() => {
    const form = document.querySelector('.search-form');
    if (!form) return;
    const input = form.querySelector('input[name="q"]');
    let timer;
    let request;

    async function search() {
        const url = new URL(form.action);
        url.search = new URLSearchParams(new FormData(form));
        // Prepínač „len porovnateľné“ nie je vo formulári, preberáme ho z adresy.
        if (new URLSearchParams(location.search).get('multi') === '1') url.searchParams.set('multi', '1');

        request?.abort();
        request = new AbortController();
        try {
            const response = await fetch(url, { signal: request.signal });
            if (!response.ok) return;
            const page = new DOMParser().parseFromString(await response.text(), 'text/html');
            for (const selector of ['.filter-panel', '#results']) {
                document.querySelector(selector).replaceWith(page.querySelector(selector));
            }
            history.replaceState(null, '', url);
        } catch (error) {
            if (error.name !== 'AbortError') throw error;
        }
    }

    input.addEventListener('input', () => {
        clearTimeout(timer);
        timer = setTimeout(search, 250);
    });
})();
