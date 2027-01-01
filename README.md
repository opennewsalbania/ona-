# Open News Albania – modeli i videos

Kjo dosje përdoret nga redaksia automatike e ONA-s.

- `modeli/` – modeli i miratuar i videos: `ona_video.py` (1080x1920, typewriter 30 karaktere/sekondë, slash-i 10101 në fund), fontet Liberation Sans dhe `10101.mp4`.
- `videot/` – videot e gatshme të lajmeve, që Postiz i merr me link publik.

Përdorimi:

    python3 modeli/ona_video.py --input burimi.mp4 --output videot/EMRI.mp4 --intro "TEMA" --category "POLITIKË" --headline "Titulli" --duration 10 --hold 4 --source-verified

Kërkon Python 3, Pillow dhe FFmpeg.

Rregulla të pronarit (1 janar 2027):

- Vetëm logoja e bardhë, lart majtas.
- Pa shkrimin „OPEN NEWS ALBANIA” poshtë titullit, në asnjë video.
