"""Put the page together: python build.py data.txt sectors.json ../index.html"""
import pathlib, sys
here = pathlib.Path(__file__).parent
page = (here / "template.html").read_text(encoding="utf-8")
for mark, text in dict(CSS=here / "style.css", SECTORS=pathlib.Path(sys.argv[2]), AUTHOR=here / "author.json", CORE=here / "core.js", HIST=here / "hist.js", SCENE=here / "scene.js", SCATTER=here / "scatter.js", XLSX=here / "xlsx.js", APP=here / "app.js", DATA=pathlib.Path(sys.argv[1])).items():
    page = page.replace(f"/*{mark}*/", text.read_text(encoding="utf-8").replace("</script", "<\\/script"), 1)
pathlib.Path(sys.argv[3]).write_text(page, encoding="utf-8")
print(f"{len(page) / 1e6:.1f} MB")
