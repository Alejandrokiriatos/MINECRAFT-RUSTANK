# Arte de GAME ANK

Imágenes ligeras para la app web (y en el futuro el bot), registradas por ID
en `art_data.py` y servidas en `/app/assets/...` con caché larga.

- `bosses/<enemy_id>.webp` — jefes
- `enemies/<enemy_id>.webp` — enemigos normales y élites
- `items/<item_id>.webp` — objetos
- `regions/<zone_id>.webp` — regiones y mazmorras
- `classes/<class_id>.webp` — retratos de clase con fondo blanco (Mi equipo y creación)

Reglas: WebP de ~720 px y decenas de KB (conexión en Cuba), sin texto en la
imagen, estilo oscuro de fantasía coherente. Como el conector de GitHub solo
sube archivos de texto, cada imagen se guarda también como
`<nombre>.webp.b64` (base64) y el servidor la decodifica al servirla; si el
`.webp` binario existe en disco, se sirve ese directamente.
