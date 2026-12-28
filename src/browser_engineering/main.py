import os.path
import socket
import ssl
import sys
import time
import tkinter
from gzip import decompress


class URL:

    sockets = {}
    cache = {}

    def __init__(self, url):
        """
        Divisione chirurgica dell URL nel costruttore
        http://example.org/index.html
          ^         ^           ^
        scheme     host        path
        """

        # General
        self.scheme = ""

        # file:///path/goes/there (default blank, no args)
        self.is_file = False
        self.path = ""

        # http[s]://example.org/index.html
        self.host = ""
        self.port = 0

        # data:text/html,Hello world!
        self.data_type = ""
        self.inline_html = ""

        # view-source:http[s]://example.org/index.html
        self.is_view_source = False

        self.scheme, url = url.split(":", 1)
        assert self.scheme in ["http", "https", "file", "data", "view-source"]

        if self.scheme == "view-source":
            self.is_view_source = True
            self.scheme, url = url.split(":", 1)
            assert self.scheme in ["http", "https"]

        if self.scheme == "data":
            self.data_type, self.inline_html = url.split(",", 1)
            if self.data_type != "text/html":
                sys.exit("error: data_type of value not equal to text/html is not supported yet")
        else:
            _, url = url.strip().split("//", 1)

            if self.scheme == "http":
                self.port = 80
            elif self.scheme == "https":
                self.port = 443
            elif self.scheme == "file":
                self.is_file = True
                self.path = url

            if not self.is_file:
                if "/" not in url:
                    url = url + "/"

                # 'host' riceve example.org
                self.host, url = url.split("/", 1)
                if ":" in self.host: # controllo delle porte nell URL
                    self.host, port = self.host.split(":", 1)
                    self.port = int(port)

                # 'path' riceve /index.html
                self.path = "/" + url


    def request(self, redirect_count = 0):
        # Non-network schemes
        if self.scheme == "data":
            return self.inline_html

        if self.is_file:
            try:
                with open(self.path, "r", encoding="utf8") as f:
                    return f.read()
            except OSError as err:
                sys.exit(f"error message file loading: {err}")

        # Cache
        cache_keys = (self.scheme, self.host, self.port, self.path)
        if cache_keys in URL.cache and time.time() < URL.cache[cache_keys][0]:
                return URL.cache[cache_keys][1]

        # Creazione 'socket' (3o/4o livello ISO/OSI)

        # tuple per riutilizzare i socket che coincidono con
        # scheme, host, port
        key = (self.scheme, self.host, self.port)

        if key in URL.sockets:
            s = URL.sockets[key]
        else:
            s = socket.socket(
                # 'address family' dice che tipo di indirizzi usare per comunicare e trovare l'host
                family=socket.AF_INET, # IPv4
                # 'type' dice il tipo di conversazione che avviene tra i due host
                type=socket.SOCK_STREAM, # stream bidirezionale ordinato e senza perdite
                # 'protocol' dice il protocollo
                proto=socket.IPPROTO_TCP, # TCP
            )
            s.connect((self.host, self.port))
            
            # TLS
            if self.scheme == "https":
                ctx = ssl.create_default_context()
                s = ctx.wrap_socket(s, server_hostname=self.host)
            
            URL.sockets[key] = s

        # Preparazione della richiesta

        headers = {
            "Host": self.host,
            "Connection": "keep-alive",
            "User-Agent": "Bartox's Browser",
            "Accept-Encoding": "gzip",
        }

        request = f"GET {self.path} HTTP/1.1\r\n"
        for k, v in headers.items():
            request += f"{k}: {v}\r\n"
        request += "\r\n"
        s.send(request.encode("utf-8"))

        # 'response' è costituita da:
        # 1. statusline (HTTP/1.1 200 OK)
        # 2. headers (Content-Type: text/html; charset=utf-8)
        # 3. body (<!DOCTYPE html><head><title>title...)
        response = s.makefile("rb")
        statusline = response.readline().decode("utf-8")
        version, status, explanation = statusline.split(" ", 2)
        response_headers = {}
        while True:
            line = response.readline().decode("utf-8")
            if line == "\r\n": break
            header, value = line.split(":", 1)
            response_headers[header.lower()] = value.strip()

        body = b""
        if "content-length" in response_headers:
            body = response.read(int(response_headers["content-length"]))
        elif response_headers["transfer-encoding"] == "chunked":
            response_bytes_accumulator = b""
            while True:
                response_raw_bytes = int(response.readline(), 16)
                response_bytes_accumulator += response.read(response_raw_bytes)
                response.read(2)
                if response_raw_bytes == 0: break
            body = response_bytes_accumulator

        if "content-encoding" in response_headers and response_headers["content-encoding"] == "gzip":
            body = decompress(body)

        content = body.decode("utf-8")

        response.close()
        if response_headers.get("connection", "").lower() == "close":
            s.close()
            del URL.sockets[key]

        # Cache
        cache_control = response_headers.get("cache-control", "").lower()

        if int(status) in [200, 404] and cache_control.split("=", 1)[0] == "max-age":
            try:
                cache_expires_at = int(cache_control.split("=", 1)[1]) + time.time()
                URL.cache[cache_keys] = (cache_expires_at, content)
            except ValueError: pass

        # Redirect
        if int(status) in range(300, 400):
            redirect_count += 1
            if redirect_count >= 7:
                raise RuntimeError("Too many redirects")

            try:
                location = response_headers["location"]
            except KeyError:
                raise RuntimeError("No location provided in the headers")

            if location[0] == "/":
                redirect = URL(self.scheme + "://" + self.host + ":" + str(self.port) + location).request(redirect_count=redirect_count)
                return redirect
            else:
                redirect = URL(location).request(redirect_count=redirect_count)
                return redirect

        return content


# ===============================

def lex(body, html_formatting=True):
    """
    Sezionamento chirurgico del body
    """

    if not html_formatting:
        return body

    in_tag = False
    text = ""
    for c in body:
        if c == "<":
            in_tag = True
        elif c == ">":
            in_tag = False
        elif not in_tag:
            text += c

    text = text.replace("&lt;", "<").replace("&gt;", ">")
    return text

WIDTH, HEIGHT = 800, 600
HSTEP, VSTEP = 13, 18

def layout(text, width = WIDTH) -> list[tuple[int, int, str]]:
    """
    Crea una tupla (x, y, character) per ogni char
    """
    display_list: list[tuple[int, int, str]] = []
    HSTEP, VSTEP = 13, 18
    cursor_x, cursor_y = HSTEP, VSTEP
    for c in text:
        if c == "\n":
            cursor_x = HSTEP
            cursor_y += VSTEP * 2
        display_list.append((cursor_x, cursor_y, c))
        cursor_x += HSTEP
        if cursor_x >= width - HSTEP: # Torna a capo
            cursor_y += VSTEP
            cursor_x = HSTEP

    return display_list

SCROLLSTEP = 100


class Browser:
    def __init__(self):
        self.scrollbar = None
        self.last_entry = None
        self.display_list = None
        self.text = None
        self.dragging_scrollbar = False
        # distanza verticale (in pixel) di cui la pagina è stata fatta scorrere
        # verso il basso rispetto alla cima del documento.
        self.scroll = 0
        self.window = tkinter.Tk()
        self.width, self.height = WIDTH, HEIGHT

        self.canvas = tkinter.Canvas(
            self.window,
            width=WIDTH,
            height=HEIGHT,
            highlightthickness=0,
            borderwidth=0,
        )
        self.canvas.tag_bind("scrollbar-rectangle", "<Button-1>", self._on_scrollbar_press)
        self.canvas.bind("<B1-Motion>", self._on_scrollbar_drag)
        self.canvas.bind("<ButtonRelease-1>", self._on_scrollbar_release)
        self.canvas.pack(fill="both", expand=1)

        # Settings and keybindings (scroll, resize,)
        self.window.bind("<Down>", self.scrolldown)
        self.window.bind("<Up>", self.scrollup)
        self.window.bind("<MouseWheel>", self._on_mouse_wheel)
        self.window.bind("<TouchpadScroll>", self._on_touchpad_scroll)
        self.window.bind("<Configure>", self.window_resize)

        # ===========================
        # Workaround for macOS + Tk 9.0.5 blank canvas until resize (cpython#164119)
        self.window.after(10, lambda: self.window.geometry(f"{WIDTH + 1}x{HEIGHT}"))
        self.window.after(20, lambda: self.window.geometry(f"{WIDTH}x{HEIGHT}"))

    def draw(self):
        self.canvas.delete("all")
        for x, y, c in self.display_list:
            # if below the window
            if y > self.scroll + self.height: continue
            # if above the window
            if y + VSTEP < self.scroll: continue
            self.canvas.create_text(x, y - self.scroll, text=c)

        # Scrollbar
        if self.height < self.display_list[-1][1]:
            # doc_height : self.height = self.height - 10 : scrollbar_length(px)
            scrollbar_length = (self.height / self.display_list[-1][1]) * (self.height - 10)
            # self.scroll / doc_height = What fraction of the way down the whole document am I? (0-1)
            # (0-1) * (self.height - 10) = Convert fraction into pixels (0,25 * 590 = 147,5)
            scrollbar_offset = 5 + (self.scroll / self.display_list[-1][1]) * (self.height - 10)
            print(scrollbar_offset)
            self.canvas.create_rectangle(
                self.width - 15, 0,
                self.width + 1, self.height + 1,
                fill="lightgray",
                outline="",
            )

            self.canvas.create_rectangle(
                self.width - 11, scrollbar_offset,
                self.width - 5, scrollbar_offset + scrollbar_length,
                fill="gray",
                outline="",
                tags="scrollbar-rectangle"
            )


            
    def load(self, url: URL):
        body = url.request()
        self.text = lex(body, html_formatting=not url.is_view_source)

        # =============================
        # Optional console debugging
        print(self.text, end="")
        # =============================

        self.display_list = layout(self.text, self.width - 15) # -15 vista la configurazione della scrollbar
        self.draw()

    # Up || Down: chiamano draw() con il nuovo
    # scroll aggiornato, pulendo il canvas per
    # la riscrittura

    def scrolldown(self, e):
        # Debug: print(str(self.display_list[-1][1]) + " " + str(self.scroll))
        # se self.scroll + height >= alla y dell'ultimo char, return
        # previene lo scroll dopo la fine della pagina
        if self.scroll + self.height >= self.display_list[-1][1]: return
        self.scroll += SCROLLSTEP
        self.draw()

    def scrollup(self, e):
        new_scroll = max(0, self.scroll - SCROLLSTEP)
        if new_scroll != self.scroll:
            self.scroll = new_scroll
            self.draw()

    def _on_mouse_wheel(self, e):
        # si presume che delta è 120
        # -x up
        # +x down
        delta_scroll = int(-1*(e.delta/2.75))
        if delta_scroll == 0: return
        if delta_scroll > 0 and (self.scroll + self.height >= self.display_list[-1][1]): return
        new_scroll = max(0, min(self.display_list[-1][1] - self.height, self.scroll + delta_scroll))
        if new_scroll != self.scroll:
            self.scroll = new_scroll
            self.draw()

        # display_list[-1][1] : height = scrollbar length : x
    def _on_touchpad_scroll(self, e):
        # -x down
        # +x up
        _, dy = self.window.tk.call("::tk::PreciseScrollDeltas", e.delta)
        if dy == 0: return
        if dy < 0 and (self.scroll + self.height >= self.display_list[-1][1]): return
        self.scroll = max(0, self.scroll - dy)
        self.draw()

    def window_resize(self, e):
        if e.widget != self.window: return # Se il widget riconfigurato non è la finestra skip
        if e.width == self.width and e.height == self.height: return # Se i params non sono cambiati skip
        if e.width <= 1 or e.height <= 1: return # Se la finestra non è ancora stata inizializzata skip
        self.width = e.width
        self.height = e.height
        self.display_list = layout(self.text, self.width - 15)
        self.draw()

    def _on_scrollbar_press(self, e):
        self.dragging_scrollbar = True
        self.drag_start_y = e.y
        self.drag_start_scroll = self.scroll

    def _on_scrollbar_drag(self, e):
        if not self.dragging_scrollbar or not self.display_list or self.height >= self.display_list[-1][1]: return
        dy = e.y - self.drag_start_y
        new_scroll = max(0, min(self.display_list[-1][1] - self.height, self.drag_start_scroll + int(dy * (self.display_list[-1][1] / (self.height - 10)))))

        if new_scroll != self.scroll:
            self.scroll = new_scroll
            self.draw()

    def _on_scrollbar_release(self, e):
        self.dragging_scrollbar = False


def main():
    raw_url = " ".join(sys.argv[1:])
    if raw_url == "":
        url = URL(f"file://{os.path.dirname(__file__)}/test_default_file.html")
    else:
        url = URL(raw_url)

    Browser().load(url)
    tkinter.mainloop()


if __name__ == "__main__":
    main()

