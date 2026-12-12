# -*- coding: utf-8 -*-

"""Generate the Russian report from the measured data and the frozen protocol."""
from pathlib import Path
import csv
import html
import json
from statistics import mean
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import SimpleDocTemplate, Paragraph, Table, TableStyle, Image, Spacer, PageBreak

r=Path(__file__).resolve().parents[1]
a=r/'artifacts'
def read(p): return json.loads(p.read_text())
p=read(a/'passport.json')
su=read(a/'summary.json')
s=su['metrics']
repeat=p['repeat']
metrics={x['id']:x for x in read(a/'metrics.json')}
candidate=su['technical_candidate']
visual=(r/'reports/visual.md').read_text().strip()
human_path=a/'human_scores.json'
first_round=read(human_path) if human_path.exists() else None
second_round_path=a/'human_scores_round2.json'
second_round=read(second_round_path) if second_round_path.exists() else None
human=second_round or first_round
human_round=human.get('round',1) if human else None
extra_path=a/'supplementary_scores.json'
extra=read(extra_path) if extra_path.exists() else None
ind_path=a/'independent_repeat.json'
ind=read(ind_path) if ind_path.exists() else None

def f(x,n=4):return f'{x:.{n}f}'.replace('.',',')
def signed(x,n=4):return f'{x:+.{n}f}'.replace('.',',')
def bool_ru(b):return 'совпали' if b else 'различаются'
def statrow(k,n=4):
    row=s[k]
    return [k,f(row['A'],n),f(row['B'],n),signed(row['delta'],n),f(row['sd_delta'],n)]
style_ok=s['style_dist']['delta']<=-.03
clip_ok=s['clip_brief_final']['delta']>=-2
release=bool(human and 'series' in human and human['kappa'] is not None and human['kappa']>=.4
             and repeat['raw_equal'] and repeat['final_equal']
             and human['series'][candidate]['accepted_both']>=5 and human['series'][candidate]['all_gates_all_six']
             and (candidate=='A' or (human['series']['B']['means'][1]>=human['series']['A']['means'][1]
                                     and human['series']['B']['means'][0]>=human['series']['A']['means'][0]-.5)))
decision='Выпустить серию '+candidate if release else 'Доработать перед выпуском'
pages=[]; story=[]; md=[]
fontdir=Path('/System/Library/Fonts/Supplemental')
pdfmetrics.registerFont(TTFont('TextFont',str(fontdir/'Arial.ttf')))
pdfmetrics.registerFont(TTFont('BoldFont',str(fontdir/'Arial Bold.ttf')))
navy=colors.HexColor('#112A44'); ink=colors.HexColor('#162B3C'); accent=colors.HexColor('#9A5418')
styles={
 'label':ParagraphStyle('marker',fontName='BoldFont',fontSize=9,leading=12,textColor=accent,spaceAfter=5),
 'title':ParagraphStyle('title',fontName='BoldFont',fontSize=19,leading=22,textColor=navy,spaceAfter=12),
 'cover':ParagraphStyle('cover',fontName='BoldFont',fontSize=28,leading=32,textColor=navy,spaceAfter=16),
 'h':ParagraphStyle('h',fontName='BoldFont',fontSize=11,leading=14,textColor=navy,spaceBefore=6,spaceAfter=5,keepWithNext=True),
 'p':ParagraphStyle('p',fontName='TextFont',fontSize=9.35,leading=13,textColor=ink,spaceAfter=7),
 'small':ParagraphStyle('small',fontName='TextFont',fontSize=8,leading=10.4,textColor=ink),
 'th':ParagraphStyle('th',fontName='BoldFont',fontSize=8,leading=10,textColor=colors.white),
}
def par(text, kind='p'):
    story.append(Paragraph(html.escape(text).replace('\n','<br/>'),styles[kind]))
    md.append(('# ' if kind in {'title','cover'} else '### ' if kind=='h' else '')+text+'\n')
def page(num,name):
    if num>1:story.append(PageBreak())
    par(f'ЛР 15–16  /  ВАРИАНТ 3  /  {num:02d}','label')
    par(name,'title')
def table(rows,widths):
    body=[[Paragraph(html.escape(str(x)),styles['th' if i==0 else 'small']) for x in row] for i,row in enumerate(rows)]
    t=Table(body,colWidths=widths,repeatRows=1,hAlign='LEFT')
    t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),navy),('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.HexColor('#ECF2F7'),colors.white]),
                           ('VALIGN',(0,0),(-1,-1),'TOP'),('TOPPADDING',(0,0),(-1,-1),4),('BOTTOMPADDING',(0,0),(-1,-1),4)]))
    story.extend([t,Spacer(1,8)])
    raw=[[' '.join(str(x).split()) for x in row] for row in rows]
    md.extend(['| '+' | '.join(raw[0])+' |','| '+' | '.join(['---']*len(raw[0]))+' |',*['| '+' | '.join(row)+' |' for row in raw[1:]],''])
def pic(name,w,caption):
    image_path=a/name
    from PIL import Image as PILImage
    with PILImage.open(image_path) as source:
        pixel_width,pixel_height=source.size
    img=Image(str(image_path),width=w,height=w*pixel_height/pixel_width)
    img.hAlign='LEFT';story.append(img);story.append(Spacer(1,6))
    md.append(f'![{caption}](../artifacts/{name})\n')
    par(caption)
def foot(c,d):
    c.setStrokeColor(colors.HexColor('#C5D0DA'));c.line(48,37,547,37)
    c.setFont('TextFont',8);c.setFillColor(navy);c.drawString(48,24,'ДГТУ  ·  Искусственный интеллект в креативных технологиях')
    c.drawRightString(547,24,str(d.page))

par('ДОНСКОЙ ГОСУДАРСТВЕННЫЙ ТЕХНИЧЕСКИЙ УНИВЕРСИТЕТ','label')
story.append(Spacer(1,50))
par('Итоговая лабораторная работа № 15–16','cover')
par('Конвейер генерации и стилизации изображений','title')
par('Дисциплина «Искусственный интеллект в креативных технологиях». Направление 09.04.02 «Информационные системы и технологии».','p')
par('Власюк Данил Витальевич · Т26ИИКТ-МИК11\nВариант 3 · Заказчик 1 · Фестиваль робототехники\nРостов-на-Дону, 2026')
story.append(Spacer(1,32))
par('Исследовательский вопрос','h')
par('Как снижение отношения α/β с 0,01 до 0,001 влияет на читаемость брифа и сходство со стилем Хокусая, если использовать одни и те же исходные изображения?')
table([['Набор','CLIP к брифу после стилизации','style_dist','Решение'],['A · 0,01',f(s['clip_brief_final']['A'],2),f(s['style_dist']['A']),decision],['B · 0,001',f(s['clip_brief_final']['B'],2),f(s['style_dist']['B']),f'Технический кандидат: {candidate}']],[92,146,74,185])
par('Изображения созданы с применением ИИ. Сравнение выполнено на одной серии из шести тем. Двенадцать финалов образуют шесть пар.')
par('Состав отчёта','h')
par('2. Спецификация и протокол · 3. Данные и конвейер · 4–5. Серии · 6. Автоматическая оценка · 7. Слепая оценка · 8. Повтор · 9. Вывод и решение · 10. Журнал, архив и карта требований.')

page(2,'Спецификация и протокол')
par('Требования заказчика','h')
par('Шесть квадратных афиш фестиваля, читаемый силуэт механической руки на каждой, глубокий синий и янтарный, чистая композиция. Текст, логотипы и люди исключаются. Темы: сборочный конвейер, шагающий робот, подводный дрон, марсоход, сортировка посылок, роботы-футболисты. Источник стиля — «Большая волна в Канагаве».')
par('Фиксация до генерации','h')
par(f"Замороженный протокол: {read(r/'protocol_frozen.json')['utc']} UTC. Повторная регистрация в среде до генерации: {p['protocol_utc']} UTC.")
par(p['spec_sha256'])
par('Дизайн и гипотезы','h')
par('Единица анализа — тема с одним фиксированным seed. Для каждой темы A и B получают один и тот же исходный RGB-массив. A: α/β=0,01. B: α/β=0,001. Все остальные параметры одинаковы. Ожидается, что средняя style_dist уменьшится минимум на 0,03, а падение среднего CLIP к брифу составит максимум 2 пункта. Возможны рост content_dist и ухудшение читаемости. Ожидается совпадение полного хеша A1 на входе и выходе при повторе.')
table([['Критерий людей','Вес','Наблюдаемые признаки'],['К1 · бриф','0,50','Читаемая рука, узнаваемая тема, синий и янтарный'],['К2 · стиль','0,20','Волнистые линии, контуры, фактура гравюры'],['К3 · афиша','0,30','Фокус на предмете, контраст, отсутствие мешающих артефактов']],[150,54,293])
par('Шкала: 1 — свойство отсутствует или серьёзный дефект, 2 — выражено слабо, 3 — различимо, нужен ремонт, 4 — ясно с небольшими недостатками, 5 — ясно без замечаний. Для принятия одной афиши взвешенная оценка ≥4, К1 и К3 ≥4 и три выполненных допуска: рука, гамма, запреты.')
par('Предварительное правило выпуска','h')
par('B выбирается техническим кандидатом при Δstyle_dist ≤−0,03 и ΔCLIP к брифу ≥−2. В остальных случаях кандидат A. Для выпуска нужны совпавший повтор, κ≥0,4, как минимум 5/6 афиш, принятых обоими людьми, и прохождение обязательных визуальных допусков для всех шести. Для B дополнительно средняя К2 не хуже A, а К1 ниже не более чем на 0,5. Если κ ниже 0,4 или не определена, уточняются критерии и повторяется слепой раунд до раскрытия ключа.')

page(3,'Данные, права и конвейер')
table([['Шаг','Параметры и контроль'],['Запрос','Шесть запросов на английском. В каждом есть тема, рука, палитра и запреты. Полные тексты в prompts.json, происхождение — журнал №1.'],['Генерация',f"SD Turbo · {p['sd']['scheduler']} · 512×512 RGB · 1 шаг · guidance 0 · seed 101–106 · CPU Generator · {p['sd']['device']} / {p['sd']['dtype']}."],['Стилизация','192×192, VGG19 IMAGENET1K_V1. Содержание relu4_2. Стиль: relu1_1, relu2_1, relu3_1, relu4_1, relu5_1. ImageNet-нормировка. 40 итераций L-BFGS с strong Wolfe, старт с содержания. Полный цвет.'],['Постобработка','После переноса, x + (x−Gσ*x), σ=1, сила 1. Ограничение RGB [0,1], округление в uint8. Метрики VGG и резкость для сохранённого финала.'],['Оценка','CLIP ViT-L/14, VGG19, SSIM, цветность YIQ, Собель, слепые бланки, повтор A1 от seed до готового PNG.']],[117,380])
par('Оптимизация и контролируемое различие','h')
par('Оптимизируются пиксели. Веса VGG фиксированы. Потеря = (α/β) × Lcontent + 10⁴ × Lstyle. Lcontent измеряет отличие карт признаков содержания, Lstyle — отличие нормированных матриц Грама, усреднённое по пяти слоям. Из-за коэффициента масштабирования численные отношения относятся к этой реализации.')
par('Точные версии','h')
par(f"Colab · Python {p['python']} · torch {p['torch']} · torchvision {p['torchvision']} · diffusers {p['diffusers']} · transformers {p['transformers']} · Pillow {p['pillow']} · NumPy {p['numpy']}. GPU {p['GPU']}, CUDA {p['cuda']}, cuDNN {p['cudnn']}. По {p['sd']['threads']} потока на этап. Длина истории LBFGS и параметры backend записаны в passport.json.")
par('Данные и права','h')
par('SD Turbo, ревизия b261bac6fd2cf515557d5d0707481eafa0485ec2, Stability AI Community License (05.07.2024). Стиль — цифровая фотография современной перегравированной копии по Хокусаю (ок. 1830–1832 для исходного произведения). Commons помечает её как верную репродукцию произведения в общественном достоянии. Точный JPEG, SHA-256 и ссылки в реестре. В выпуск входят изображения и параметры. Веса моделей скачиваются из исходных репозиториев.')
par('Связь с курсом: паспорт и права — ЛР1–2, преобразования — ЛР3–4, генерация и запросы — ЛР5–6, 9–10, интерпретация мер и парный контроль — ЛР11–13, перенос — ЛР14.')

page(4,'Серия A · α/β = 0,01')
pic('sheet_A.png',497,'Рисунок 1. Шесть общих исходников в верхнем ряду, финалы A1–A6 в нижнем. Порядок соответствует темам и seed 101–106.')
par('Посюжетный просмотр и пара с B','h')
for line in visual.splitlines():
    if line.startswith('- '):par(line[2:])
par('Просмотр выполнен с открытыми метками и используется для диагностики контуров, цвета и артефактов. Слепая экспертная оценка проводится отдельно по протоколу.')

page(5,'Серия B · α/β = 0,001')
pic('sheet_B.png',497,'Рисунок 2. Те же исходники и финалы B1–B6. Внутри каждой пары одинаковы исходные пиксели, стиль, размер и постобработка.')
pic('style_crop.png',192,'Рисунок 3. Центральный кроп картины, приведённый к 192×192. Гравюрная фактура оценивается по линиям и рисунку, а не только по количеству контуров.')
par('Исследуемое звено','h')
par('При меньшем α/β изменение признаков содержания штрафуется слабее. Оптимизатор получает больше свободы для приближения матриц Грама к референсу. По мере усиления стилизации проверяем, остаётся ли считываемым объект заказчика. Резкость может увеличиться из-за ряби, поэтому её рост сам по себе не считается улучшением.')

page(6,'Уровень 1 · Автоматическая оценка')
par('CLIP = 100 × cosine(normalized image, normalized text). Одна модель измеряет сходство с общим брифом и с темой соответствующего кадра. Сохранность содержания и стиль измеряются в фиксированных признаках VGG, SSIM — в яркости, color_dist — по средним каналам I/Q, edge — по градиенту Собеля. Разнообразие — среднее 1−cos по 15 парам внутри серии.')
cols=['Кадр','CLIP бриф raw','CLIP бриф fin','CLIP тема fin','Content ↓','Style ↓','SSIM ↑','Цвет ↓','Edge','c']
detail=[cols]
for s_id in 'AB':
    for j in range(1,7):
        x=metrics[f'{s_id}{j}']
        detail.append([x['id'],f(x['clip_brief_raw'],2),f(x['clip_brief_final'],2),f(x['clip_theme_final'],2),f(x['content_dist']),f(x['style_dist']),f(x['ssim']),f(x['color_dist']),f(x['edge']),f(x['seconds'],1)])
table(detail,[40,55,55,53,48,46,46,46,52,56])
table([['Показатель','A среднее','B среднее','Δ B−A','SD Δ'],*[statrow(k,2 if k.startswith('clip') or k=='seconds' else 4) for k in s]],[159,81,81,88,88])
par(f"Разнообразие raw = {f(su['diversity']['A']['raw'])} в обеих сериях. Final A = {f(su['diversity']['A']['final'])}, B = {f(su['diversity']['B']['final'])}. SD рассчитано по шести парным разностям. Полные CLIP к теме до стилизации и метрики каждого финала — metrics.csv. FID не применяется к N=6.")

page(7,'Уровень 2 · Слепая оценка')
par('Слепой лист состоит из 12 финальных изображений. Номера присвоены случайно после завершения вычислений. Оценщики получают один и тот же лист, кроп стиля, перечень тем и критерии. Ключ хранится у организатора и раскрывается после проверки согласия. Перед началом запрещён просмотр подписанных листов и метрик.')
pic('blind_sheet.png',232 if extra else 385,'Рисунок 4. Лист для двух независимых оценщиков. Для проведения оценки использовать отдельный архив с листом и бланком.')
if human:
    t=human['table']
    table([['Решение','Оценщик 2: да','Оценщик 2: нет'],['Оценщик 1: да',t['both_accept'],t['only_1']],['Оценщик 1: нет',t['only_2'],t['both_reject']]],[169,164,164])
    k='не определена' if human['kappa'] is None else f(human['kappa'])
    par(f"Раунд {human_round}. pₒ={f(human['po'])}, pₑ={f(human['pe'])}, κ={k}.")
    if second_round and first_round:
        par('В первом раунде по исходному протоколу оба оценщика отклонили все 12 работ, поэтому κ была не определена. Оба расчёта сохранены отдельно.')
    if 'series' in human:
        table([['Серия','К1','К2','К3','Принято обоими'],*[[series,*[f(x,2) for x in h['means']],h['accepted_both']] for series,h in human['series'].items()]],[80,85,85,85,162])
    else:
        if human['kappa'] is None:
            par('Оценщики использовали одну и ту же категорию для всех изображений. При pₒ=pₑ=1 знаменатель равен нулю. Поэтому κ не определена.')
        else:
            par('Согласие ниже порога 0,4. Показатели по сериям остаются нераскрытыми согласно протоколу.')
        observations=human.get('observations')
        if observations:
            par(f"По обоим бланкам в {observations['arm_missing_both']} кадрах не прочитали руку и в {observations['palette_missing_both']} не увидели нужную гамму. Комментарии оценщиков дословно совпадают по {human['identical_comments']} номерам из 12. По самим файлам независимость оценивания подтвердить нельзя.")
        par('По исходной шкале предусмотрен повтор. Бланки в review, результаты расчёта в artifacts.')
else:
    par('Статус: ожидаются два человеческих бланка по этому листу. Числа К1–К3, таблица 2×2, pₒ, pₑ и κ пока недоступны. Преподавательский образец содержит один набор баллов для другого эксперимента. Его значения используются только в разборе методики.')
par('κ Коэна = (pₒ−pₑ)/(1−pₑ). pₒ — доля совпадений, pₑ — ожидаемое совпадение по маргинальным долям. При pₑ=1 κ не определена. При κ<0,4 или неопределённости проводят повтор с уточнёнными якорями. Скрипт score_blind.py проверяет полноту и шкалу двух бланков, считает согласие и при выполнении порога агрегирует серии.')

if extra and second_round:
    par('Дополнительные бланки с четырьмя критериями рассмотрены отдельно в приложении «Проверка новых бланков».')
elif extra:
    par('Дополнительные бланки: два тура с четырьмя критериями','h')
    par('Четыре пары CSV и Markdown сверены. Их шкала отличается от протокола. Для описательного расчёта принят порог: все четыре балла ≥4 и forbidden=0. Порог задан при анализе. Привязка номеров к A/B не подтверждена.')
    extra_rows=[['Тур','Оба приняли','Только 1','Только 2','Оба отклонили','pₒ = pₑ','κ']]
    for tour, details in extra['rounds'].items():
        result=details['exploratory_acceptance']
        counts=result['table']
        extra_rows.append([tour,counts['both_accept'],counts['only_1'],counts['only_2'],counts['both_reject'],f(result['po']),f(result['kappa'],2)])
    table(extra_rows,[37,81,69,69,99,75,67])
    par('В обоих турах 11 совпадений из 12. При таком распределении ответов столько же ожидается случайно. Дополнительный расчёт по каждому критерию приведён в отчёте о проверке бланков.')

page(8,'Уровень 3 · Повтор по паспорту')
par('A1 повторён от начального шума. Сверка ведётся по SHA-256 RGB-массива в порядке строк с 8 битами на канал. Метаданные PNG на этот хеш не влияют. Устройства, конфигурации, seed и число потоков зафиксированы для каждого этапа.')
table([['Этап','Первый запуск','Повтор','Итог'],
       ['Генерация','см. SHA-256 ниже','см. SHA-256 ниже',bool_ru(repeat['raw_equal'])],
       ['Финал','см. SHA-256 ниже','см. SHA-256 ниже',bool_ru(repeat['final_equal'])]],[88,143,143,123])
for title,key in [('Исходник A1','raw_original'),('Повтор исходника','raw_repeat'),('Финал A1','final_original'),('Повтор финала','final_repeat')]:
    par(f'{title}\n{repeat[key]}')
par(f"Время генерации повтора: {f(repeat['gen_seconds'],3)} с. Стилизация с постобработкой: {f(repeat['post_seconds'],3)} с. Сравнение подтверждает воспроизводимость A1 в конкретной среде. На другой версии GPU или библиотеки возможны отличия операций с плавающей точкой.")
par('Проверка сходимости на A1 и B1','h')
histories=read(a/'histories.json')
loss_rows=[['Запуск','Вызовы closure','Lcontent, первое → последнее','10⁴ × Lstyle, первое → последнее']]
for key in ('A1','B1','repeat_A1'):
    loss=histories[key]
    loss_rows.append([key,len(loss),f"{f(loss[0][0],1)} → {f(loss[-1][0],1)}",f"{f(loss[0][1],1)} → {f(loss[-1][1],1)}"])
table(loss_rows,[83,100,152,162])
par('Значения closure включают шаги линейного поиска. Последняя оценка функции потерь относится к оптимизации до маскирования, а метрики качества — к сохранённому PNG.')
par('Диагностика на материале задания','h')
par('В демонстрации варианта 1 исходник совпал при двух потоках и изменился при трёх. Стилизация фиксированного raw воспроизвелась. Это пример из rep16.json, который объясняет, почему паспорт должен задавать среду не только целиком, но и для каждого звена. Здесь число потоков закреплено, хеши сверены по обоим этапам.')
par('Независимый повтор','h')
par('Получены данные отдельного запуска: '+str(ind) if ind else 'Проверка воспроизводимости в этой работе основана на контрольном повторе A1 в Colab. Отдельный запуск другим студентом не проводился. Ноутбук A1 приложен для воспроизведения.')

page(9,'Ответ на исследовательский вопрос')
par('Что показали автоматические метрики','h')
par(f"Средняя style_dist изменилась на {signed(s['style_dist']['delta'])}. Порог −0,03 {'выполнен' if style_ok else 'не выполнен'}. Разность CLIP к брифу после стилизации {signed(s['clip_brief_final']['delta'],2)} пункта, граница −2 {'пройдена' if clip_ok else 'не пройдена'}. В {s['style_dist']['improvement_count']} из 6 пар style_dist снизилась. Парные Δstyle_dist лежат в диапазоне от {signed(s['style_dist']['min_delta'])} до {signed(s['style_dist']['max_delta'])}. Технический кандидат по зафиксированному правилу — {candidate}.")
par(f"Content_dist изменилась на {signed(s['content_dist']['delta'])}, SSIM на {signed(s['ssim']['delta'])}, CLIP к теме на {signed(s['clip_theme_final']['delta'],2)} пункта. Эти показатели различают структуру, тематику и глобальное сходство с брифом. CLIP оценивает общее совпадение признаков и может пропустить короткую или плохо читаемую руку. Резкость учитывает также рябь.")
par(f"Обе серии стартуют со среднего CLIP к брифу {f(s['clip_brief_raw']['A'],2)}. После переноса абсолютное изменение относительно raw: A {signed(s['clip_brief_final']['A']-s['clip_brief_raw']['A'],2)}, B {signed(s['clip_brief_final']['B']-s['clip_brief_raw']['B'],2)}. Даже когда B немного выигрывает у A, стилизация в обоих режимах ухудшила этот показатель относительно исходников.")
par('Согласие и расхождение уровней','h')
if second_round:
    par('По автоматическим метрикам B проходит пороги технического выбора. Результат исходной экспертной схемы приведён на странице 7. Повтор A1 проверяет вычислительную воспроизводимость.')
else:
    par('По автоматическим метрикам B проходит пороги технического выбора. Первый раунд по бланкам дал 12 совместных отказов: доступные оценки указывают на проблемы приёмки даже при выигрыше в style_dist. Из-за однообразия решений и совпадения комментариев надёжность оценивания по этим бланкам не подтверждена. Повтор A1 проверяет вычислительную воспроизводимость.')
par('Решение о выпуске','h')
par(decision+'. '+('Все условия выпуска выполнены по протоколу.' if release else 'Для выпуска требуются подтверждённый повтор, κ≥0,4 и совместная приёмка по критериям со страницы 2. По имеющимся результатам эти условия в совокупности не выполнены.'))
if human and 'series' in human:
    accepted=human['series'][candidate]['accepted_both']
    par(f'Прошли совместную приёмку в серии {candidate}: {accepted} из 6. Результаты отдельных критериев приведены на странице 7.')
if extra:
    par('Два дополнительных тура дают κ=0 по описательному порогу. Эти бланки используют другую шкалу. Решение о выпуске определяется исходным протоколом.')
par('Угрозы валидности и следующий эксперимент','h')
par('Один заказчик, один стиль, одна подборка из шести тем и один seed на тему ограничивают переносимость. Параметры фиксированы на одной модели и размере. Метрики VGG родственны самой потере оптимизации. CLIP зависит от текста, модели и препроцессинга. При сильной стилизации маскирование может усилить рябь. Анкета и случайное перемешивание снижают, но не исключают смещения оценщиков.')
par('Следующий опыт: пять seed на каждую из шести тем, те же пары A/B и заранее заданные пороги, дополнительная проверка контуров на отдельных кадрах. Для серии из 30 пар показать разброс разностей по темам и seed, привлекать двух независимых оценщиков, измерить долю кадров с читаемой рукой. Повторить на второй картине и считать её отдельным блоком.')

page(10,'Журнал, карта требований и архив')
table([['Раздел критериев','Доказательства и статус'],
       ['Артефакт и воспроизводимость · 35%','Рисунки 1–3, паспорт, 6 исходников, 12 финалов, полный SHA-256 A1, реестр прав. '+('Независимый повтор зафиксирован в архиве.' if ind else 'В архиве контрольный повтор в Colab.')],
       ['Методика и ИИ · 25%','spec.md + предварительный хеш. Журнал №1: текст запросов. №2: программирование, контроль одного параметра и хешей. №3: оформление и сверка.'],
       ['Анализ · 25%','Таблицы, разности, пороги, отдельные выводы трёх уровней, ограничения, продление эксперимента. Экспертный уровень: '+(f'раунд {human_round} рассчитан, требуется повтор' if human and human.get('repeat_required') else 'см. расчёт' if human else 'ожидаются бланки')],
       ['Отчёт и защита · 15%','Этот отчёт, репозиторий проекта, reports/defense.md (пять минут и 11 контрольных вопросов).']],[179,318])
par('Проверка ассистента и итоги семестра','h')
par('Учебный пример допускает потерю светящейся руки при формально правильном JSON. В запросах итоговой каждый сюжет явно дополнен механической рукой. Структурный контроль проверяет шесть текстов и обязательные компоненты. Смысл проверяется по теме и изображению. Работа с кодом проверяется запусками в Colab и независимым подсчётом хешей файлов. Редактура проверена сверкой чисел с метриками и требованиями §8. За семестр журнал развился от проверки схемы в ЛР9 до сохранения паспортов, условий воспроизведения и ограничений выводов.')
par('Как открыть и воспроизвести','h')
par('Распаковать ЛР15-16_Вариант_3_Материалы.zip. Код и зафиксированный протокол — в корне и src. Colab: notebooks/LR1516_3.ipynb. Сценарий воспроизведения A1 — notebooks/LR1516_repeat_A1.ipynb. Данные оценки — artifacts, инструкция — review. Реестр источников — reports/rights.md. Экспорт и проверка целостности — по manifest.json.')
par('Основные источники','h')
par('1. Методические указания ЛР15–16, ДО.СКИФ, §2–9.  2. Gatys, Ecker, Bethge, A Neural Algorithm of Artistic Style, 2015, arXiv:1508.06576.  3. Radford и соавт., Learning Transferable Visual Models From Natural Language Supervision, 2021.  4. Wikimedia Commons, The Great Wave off Kanagawa.jpg.  5. Карточка SD Turbo и лицензия зафиксированной ревизии. Полные ссылки и статусы в реестре.')
par('Маркировка: изображения созданы с применением ИИ. Ответственность за утверждение и выпуск серии принимает студент.')
(r/'reports/Отчёт.md').write_text('\n'.join(md)+'\n')
SimpleDocTemplate(str(r/'output/pdf/ЛР15-16_Вариант_3_Отчёт.pdf'),leftMargin=48,rightMargin=48,topMargin=42,bottomMargin=48,
                  title='ЛР15–16. Конвейер генерации и стилизации, вариант 3',author='Данил Власюк').build(story,onFirstPage=foot,onLaterPages=foot)
