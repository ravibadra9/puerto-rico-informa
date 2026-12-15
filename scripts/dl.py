import json, os, re, subprocess, sys, urllib.request, html
out = sys.argv[1]
T = "https://www.telemundopr.com"
S = {
 "01-bayamon": [T+"/video/noticias/telenoticias/buscan-a-cuatro-sospechosos-tras-doble-asesinato-en-bayamon/2869678/",
   "https://wapa.tv/noticias/locales/sal-an-de-comprar-comida-asesinan-a-tiros-a-dos-hombres-en-centro-comercial-de/article_c676e295-ec3e-46f5-8366-65b3731f4f3b.html",
   "https://www.metro.pr/noticias/2026/12/14/matan-a-dos-hombres-en-shopping-center-de-bayamon"],
 "02-anasco": ["https://www.metro.pr/noticias/2026/12/15/asesinan-a-hombre-en-residencial-de-anasco",
   "https://www.elnuevodia.com/noticias/seguridad/notas/asesinan-a-un-hombre-en-un-residencial-en-anasco/"],
 "03-dorado": [T+"/video/programas/dia-a-dia-programas-2/radicaran-cargos-contra-madre-que-habria-amarrado-a-su-hijo-a-un-arbol-en-dorado/2870009/",
   "https://www.metro.pr/noticias/2026/12/15/cruel-castigo-amarran-a-nino-a-un-arbol-en-dorado"],
 "04-fbi-vega-baja": [T+"/noticias/puerto-rico/fbi-y-policia-ejecutan-operativo-en-vega-baja/2869863/",
   "https://wapa.tv/noticias/locales/fbi-y-polic-as-allanan-residencia-en-vega-baja-por-caso-de-narcotr-fico/article_c6a284f2-7f79-41e2-a406-1d80a64a09e3.html"],
 "05-camuy": ["https://wapa.tv/noticias/locales/padre-e-hijo-entre-cuatro-arrestados-vinculados-a-tiroteo-de-menor-en-camuy/article_9d4e1656-9ade-45a8-9569-aa2e77d160b2.html"],
 "06-cayey": ["https://www.metro.pr/noticias/2026/12/15/hombre-se-entra-a-tiros-con-la-policia-en-cayey/",
   "https://radarboricua.com/tiroteo-en-cayey/"],
 "07-fajardo": [T+"/noticias/puerto-rico/arrestan-a-cinco-personas-e-intervienen-con-menores-en-allanamiento-en-fajardo/2869870/",
   "https://presenciapr.com/arrestan-a-cinco-personas-y-ocupan-drogas-y-efectivo-durante-allanamiento-en-residencial-de-fajardo/"],
 "08-isabela": ["https://www.primerahora.com/noticias/policia-tribunales/notas/motociclista-de-62-anos-sale-expulsado-tras-esquivar-perro-en-isabela/",
   "https://radarboricua.com/motociclista-herido-isabela/"],
 "09-puerto-nuevo": [T+"/noticias/puerto-rico/ocupan-mascara-de-payaso-arma-droga-municiones-en-operativo-en-puerto-nuevo/2866572/",
   "https://www.primerahora.com/noticias/policia-tribunales/notas/ocupan-pistola-cargadores-balas-drogas-y-hasta-mascara-de-payaso-en-puerto-nuevo/"],
 "10-carolina-agresion": [T+"/video/noticias/telenoticias/adulto-mayor-habla-tras-brutal-agresion-en-estacionamiento/2869698/"],
}
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
for name, urls in S.items():
    d = os.path.join(out, name); os.makedirs(d, exist_ok=True)
    vid = None; photos = 0
    for i, u in enumerate(urls):
        host = u.split("/")[2]
        if not vid:
            try:
                r = subprocess.run(["yt-dlp", "--ignore-config", "--no-playlist", "-f", "bv*[height<=720]+ba/b[height<=720]/b",
                    "--max-filesize", "150M", "--merge-output-format", "mp4", "--restrict-filenames",
                    "-o", os.path.join(d, "video.%(ext)s"), u], capture_output=True, text=True, timeout=150)
                f = [x for x in os.listdir(d) if x.startswith("video.") and x.endswith(".mp4")]
                if f: vid = host
                else: print(" ", name, host, "video fail:", (r.stderr.strip().splitlines() or ["?"])[-1][:200])
            except subprocess.TimeoutExpired:
                print(" ", name, host, "video timeout")
        try:
            page = urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=25).read().decode("utf8", "ignore")
            m = re.search(r'<meta[^>]+property=["\']og:image["\'][^>]+content=["\']([^"\']+)', page) or \
                re.search(r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:image["\']', page)
            if not m: print(" ", name, host, "no photo tag"); continue
            resp = urllib.request.urlopen(urllib.request.Request(html.unescape(m.group(1)), headers=UA), timeout=25)
            ct = resp.headers.get_content_type()
            ext = {"image/jpeg": "jpg", "image/png": "png", "image/webp": "webp"}.get(ct)
            if not ext: print(" ", name, host, "photo type", ct); continue
            b = resp.read(15_000_000)
            open(os.path.join(d, f"photo{i+1}-{host.replace('www.','')}.{ext}"), "wb").write(b); photos += 1
        except Exception as e:
            print(" ", name, host, "photo fail:", str(e)[:150])
    print(f"== {name} | video: {vid or 'NO'} | photos: {photos}", flush=True)
