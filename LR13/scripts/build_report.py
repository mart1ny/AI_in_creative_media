# -*- coding: utf-8 -*-
"""Build the variant 3 report from exported cloud outputs."""
from pathlib import Path
import html
import json
import statistics

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Image, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

root = Path(__file__).resolve().parents[1]
art = root / "artifacts"
reports = root / "reports"

def read(name):
    return json.loads((art / name).read_text())

passport = read("passport.json")
series = read("per_seed.json")
summary = read("summary.json")["rows"]
curve = read("curve.json")
control = read("gaussian_control.json")
for metric, avg_a, sd_a, avg_b, delta, ratio, flag in summary:
    a = [r[metric] for r in series["A"]]
    b = [r[metric] for r in series["B"]]
    assert [r["seed"] for r in series["A"]] == [101, 102, 103, 104, 105]
    assert [r["seed"] for r in series["A"]] == [r["seed"] for r in series["B"]]
    assert abs(avg_a-statistics.mean(a)) < 1e-8
    assert abs(avg_b-statistics.mean(b)) < 1e-8
    assert abs(sd_a-statistics.stdev(a)) < 1e-8
    assert abs(delta-(avg_b-avg_a)) < 1e-8
    assert abs(ratio-abs(delta)/sd_a) < 1e-8
    assert flag == (abs(delta) > 2*sd_a)
for point in curve:
    assert len(point["values"]) == 5
    assert abs(point["mean"]-statistics.mean(point["values"])) < 1e-8
    assert abs(point["sd"]-statistics.stdev(point["values"])) < 1e-8
assert next(x for x in curve if x["n"] == 1000)["values"] == [x["fid"] for x in series["A"]]

sizes = [r["n"] for r in curve]
fig, ax = plt.subplots(figsize=(7.1, 3.5), layout="constrained")
ax.errorbar(sizes, [r["mean"] for r in curve], yerr=[r["sd"] for r in curve],
            fmt="o-", capsize=4, color="#175a81")
ax.set_xscale("log", base=2)
ax.set_xticks(sizes, [str(n) for n in sizes])
ax.set_xlabel("Изображений на сторону")
ax.set_ylabel("FID")
ax.grid(alpha=.22)
fig.savefig(art / "fid_vs_n.png", dpi=180)
plt.close(fig)

pdfmetrics.registerFont(TTFont("Body", "/System/Library/Fonts/Supplemental/Arial.ttf"))
pdfmetrics.registerFont(TTFont("Bold", "/System/Library/Fonts/Supplemental/Arial Bold.ttf"))
body = ParagraphStyle("body", fontName="Body", fontSize=10.5, leading=15, spaceAfter=8)
heading = ParagraphStyle("heading", parent=body, fontName="Bold", fontSize=15, leading=19, spaceBefore=11, keepWithNext=True)
flow, md = [], []
def p(value):
    flow.append(Paragraph(html.escape(value), body))
    md.extend([value, ""])

def h(value):
    flow.append(Paragraph(html.escape(value), heading))
    md.extend(["## " + value, ""])

def table(rows, widths=None):
    tab = Table([[Paragraph(html.escape(str(x)), body) for x in row] for row in rows], colWidths=widths, repeatRows=1)
    tab.setStyle(TableStyle([("BACKGROUND", (0,0), (-1,0), colors.HexColor("#e6f1f7")),
                             ("ROWBACKGROUNDS", (0,1), (-1,-1), [colors.white, colors.HexColor("#f4f7f9")]),
                             ("VALIGN", (0,0), (-1,-1), "TOP"),
                             ("LINEBELOW",(0,0),(-1,0),.5,colors.HexColor("#889faf"))]))
    flow.extend([tab, Spacer(1,10)])
    md.extend(["| "+" | ".join(map(str,rows[0]))+" |", "| "+" | ".join(["---"]*len(rows[0]))+" |"])
    md.extend("| "+" | ".join(map(str,row))+" |" for row in rows[1:])
    md.append("")

def image(name, width, height):
    flow.append(Image(str(art/name), width=width, height=height))
    md.extend([f"![{name}](../artifacts/{name})",""])

fid = summary[0]
percent = 100*fid[4]/fid[1]
h("ЛР13. Оценка изображений с помощью FID")
p("Власюк Данил Витальевич, Т26ИИКТ-МИК11 · Вариант 3")
p("Цель работы — измерить, насколько FID одной GAN зависит от интерполяции и размера подвыборки.")
h("Протокол и гипотезы")
for para in (root/"journal.md").read_text().split("\n\n")[1:]:
    p(para.strip())
h("Данные и расчёт")
p("Сцена «диск» размером 32×32. В Colab обучена одна базовая GAN в течение 3000 шагов с seed 101. Реальный пул — первые 2048 сцен train. Пул подделок — 2048 изображений base_3000, seed генерации 3500, округление в uint8. Для A и B использовали одни индексы и один размер выборки.")
p("В A обе стороны увеличивались билинейно с align_corners=False, в B — методом ближайшего соседа. Inception получает кадры 299×299 и преобразует диапазон [0,1] в [-1,1]. Используется блок pool3 с 2048 признаками.")
p("FID складывает квадрат разности средних и ковариационную составляющую Фреше. FID∞ — свободный член линейной регрессии по 1/N при N = 250, 500, 1000. KID×1000 — несмещённая оценка MMD² с кубическим полиномиальным ядром. Время измеряет один FID по готовым признакам.")
h("Паспорт")
p(f"Google Colab, запуск {passport['started']} (UTC). Python {passport['python'].split()[0]}, torch {passport['torch']}, torchvision {passport['torchvision']}, NumPy {passport['numpy']}, pytorch-fid {passport['pytorch_fid']}. Обучение {passport['training_device']}, признаки {passport['feature_device']}, потоков PyTorch {passport['threads']}. Конфигурации и SHA-256 исходников в artifacts/passport.json.")
flow.append(PageBreak())
h("Результаты по пяти подвыборкам")
rows = [["Метрика","A","s(A)","B","Δ","abs(Δ)/s","Порог 2s","Допуск"]]
for m, a, sd, b, d, ratio, flag in summary:
    tol = {"fid":.05*a,"fid_inf":.05*a,"kid":5,"seconds":.10*a}[m]
    rows.append([m, f"{a:.3f}",f"{sd:.3f}",f"{b:.3f}",f"{d:+.3f}",f"{ratio:.2f}","да" if flag else "нет","да" if abs(d)>tol else "нет"])
table(rows, [63,58,56,58,58,65,58,49])
table([["Seed","FID A","FID B","Δ"]]+[[a["seed"],f"{a['fid']:.3f}",f"{b['fid']:.3f}",f"{b['fid']-a['fid']:+.3f}"] for a,b in zip(series["A"],series["B"])])
p(f"FID изменился на {fid[4]:+.3f} ({percent:+.2f}%). Порог 2s(A) {'превышен' if fid[6] else 'не достигнут'}, допуск 5% {'превышен' if abs(percent)>5 else 'не достигнут'}. Снижение FID {'наблюдается' if percent<0 else 'не наблюдается'}. Изменение оценивает чувствительность признаков к интерполяции при общей модели и одинаковых кадрах.")
p("Прогноз направления FID и превышения 2s(A) подтвердился. Ожидаемые 10% и практический порог 5% не достигнуты. KID изменился в противоположную сторону и превысил оба порога. FID∞ и время остались в пределах обоих порогов.")
p("Критерий 2s(A) сравнивает разность с разбросом A. Пять подвыборок отражают разброс оценивания одной GAN. Статистический тест в этом опыте не проводился.")
h("Проверка на известном распределении")
p(f"Две независимые выборки N(0,I), размерность 2048. При 500 наблюдениях FID = {control['500']:.3f}, при 2000 — {control['2000']:.3f}. Истинное расстояние распределений равно нулю. Конечные выборки имеют разные оценки средних и ковариаций, поэтому эмпирический FID положителен.")
flow.append(PageBreak())
h("Влияние размера подвыборки")
image("fid_vs_n.png", 478, 236)
table([["N","FID, среднее","Выборочное SD"]]+[[r["n"],f"{r['mean']:.3f}",f"{r['sd']:.3f}"] for r in curve])
p(f"При bilinear средний FID меняется с {curve[0]['mean']:.3f} при N=125 до {curve[-1]['mean']:.3f} при N=2000. Для каждой точки использованы пять подвыборок. Полосы показывают одно выборочное SD. Сравнение моделей требует одинаковых N и предобработки.")
h("Справочный результат преподавателя")
ref = next(x for x in (root/"reference/results_30_summary.txt").read_text(encoding="utf-8-sig").splitlines() if x.startswith("3|"))
teacher = next(x for x in ref.split("|")[-1].split() if x.startswith("fid:")).split(":")[1].split("/")
p(f"В сводке преподавателя FID варианта 3 составил {teacher[0]} для A и {teacher[2]} для B. Это отдельный прогон Engee. Здесь обе схемы используют пулы одинакового размера 2048 и идентичные индексы. В присланном extract для nearest пулы урезаны до 1024, поэтому сравнение из методички также зависит от состава доступной выборки.")
flow.append(PageBreak())
h("Образцы A и B")
p("Одинаковые 32 изображения из подвыборки seed 101. Листы показывают результат масштабирования и уменьшены для печати.")
p("A · bilinear")
image("samples_bilinear.png", 450, 225)
p("B · nearest")
image("samples_nearest.png", 450, 225)
p((reports/"visual_review.md").read_text().strip())
flow.append(PageBreak())
h("Ограничения и воспроизводимость")
p("Inception обучена на естественных изображениях, поэтому её признаки ограниченно отражают качество простых синтетических дисков. FID зависит от размера выборки и оценивает только первые два момента признаков. FID∞ по трём точкам чувствителен к составу выборок, а несмещённый KID может оказаться отрицательным.")
p("Опыт охватывает одну GAN, обучающую реальную выборку и две интерполяции. Подготовка ограничена четырьмя пулами признаков варианта 3, поэтому дополнительные чекпойнты и GAN с сильным дискриминатором из демонстрации остаются в справочных материалах. Для воспроизведения запустить ноутбук в Colab. Исходный протокол, код, метрики, паспорт, график и листы приложены.")
p("Источники по методичке: Heusel и др. arXiv:1706.08500, Chong и Forsyth arXiv:1911.07023, Parmar и др. arXiv:2104.11222, Bińkowski и др. arXiv:1801.01401. Пакет pytorch-fid 0.3.0 указан в методичке с лицензией Apache 2.0. Сцены синтетические и создаются кодом ЛР7.")
h("Ответы для защиты")
for answer in (reports/"control_answers.md").read_text().strip().splitlines():
    p(answer)
def footer(canvas, doc):
    canvas.setFont("Body", 8)
    canvas.drawString(43, 26, "ЛР13 · Вариант 3 · Власюк Д. В.")
    canvas.drawRightString(552, 26, str(doc.page))
SimpleDocTemplate(str(root/"output/pdf/ЛР13_Вариант_3_Отчёт.pdf"), leftMargin=42, rightMargin=42,
                  topMargin=36, bottomMargin=42).build(flow, onFirstPage=footer, onLaterPages=footer)
(reports/"ЛР13_Вариант_3_Отчёт.md").write_text("\n".join(md))
print("Verified and built report")
