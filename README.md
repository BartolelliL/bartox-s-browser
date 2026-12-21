# Bartox's browser

Svolgimento (senza AI 😱) del "Web Browser Engineering" di Pavel Panchekha & Chris Harrelson (https://browser.engineering)

## Architettura attuale

```
class URL:
    def __init__(url)
    def request()

def lex(body)
const WIDTH, HEIGHT
const HSTEP, VSTEP
def layout(text)
const SCROLL_STEP

class Browser:
    def __init__()
    def draw()
    def load(url: URL)
    def scrolldown(e)
```