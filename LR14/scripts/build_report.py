# -*- coding: utf-8 -*-
from pathlib import Path
import json,html
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.styles import getSampleStyleSheet,ParagraphStyle
from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer,Image,Table,TableStyle,PageBreak
from reportlab.lib import colors
r=Path(__file__).resolve().parents[1]; a=r/'artifacts'
p=json.loads((a/'passport.json').read_text()); res=json.loads((a/'results.json').read_text()); pre=json.loads((a/'pre_run.json').read_text()); h=json.loads((a/'histories.json').read_text())
rows=[['Метрика','A','B','B - A','Допуск','Эффект']]
for k,t in pre['tolerances'].items():
 x,y=res['A'][k],res['B'][k]; d=y-x
 rows.append([k,f'{x:.4f}',f'{y:.4f}',f'{d:+.4f}',str(t),'да' if abs(d)>t else 'нет'])
rows.append(['seconds',str(res['A']['seconds']),str(res['B']['seconds']),f"{res['B']['seconds']-res['A']['seconds']:+.1f}",'30%','описательно'])
intro=f'''# Лабораторная работа №14. Перенос художественного стиля

Власюк Данил Витальевич, группа Т26ИИКТ-МИК11. Вариант 3.

## Цель и постановка
Исследовать влияние глубины слоя содержания на оптимизационный перенос художественного стиля. Пара: афиша фестиваля робототехники и «Большая волна в Канагаве». В режиме A используется relu4_2; в B - relu2_2. Это единственный изменяемый параметр. Оптимизируются пиксели изображения, веса VGG19 фиксированы. Потеря: ratio × Lcontent + 10000 × Lstyle, где ratio=0.01. Матрицы Грама нормируются на число каналов и пространственных позиций.

## Гипотезы и допуски до запуска
Запись UTC: {pre['time_utc']}. Ожидается рост SSIM больше 0.03 и content_dist на фиксированном relu4_2 больше 0.03; изменение style_dist меньше 0.03, color_dist меньше 0.005. Для времени принят описательный допуск 30%. Повтор A должен дать одинаковые пиксели. Допуски практические, статистическую значимость не устанавливают.

## Среда и фиксированные условия
Расчёт выполнен в Google Colab, CPU; Python {p['python']}, torch {p['torch']}, torchvision {p['torchvision']}, {p['threads']} потока. VGG19 IMAGENET1K_V1, нормировка ImageNet. Размер входов 192×192, центральный квадрат после масштабирования меньшей стороны; пять слоёв стиля, равные веса. L-BFGS, 40 итераций, strong_wolfe, старт с содержания, seed 101, полный перенос цвета. Полные конфигурации и хеши входов сохранены в passport.json. Начало {p['start_utc']}, конец {p['end_utc']}.

## Данные и права
Содержание сгенерировано заново в Colab: stabilityai/sd-turbo, ревизия {p['content_model_revision']}, seed 101, 1 шаг, guidance_scale=0, 512×512, float32 CPU. Бриф: {p['content_prompt']}.
Карточка модели и условия: https://huggingface.co/stabilityai/sd-turbo ; лицензия фиксированной ревизии: https://huggingface.co/stabilityai/sd-turbo/blob/{p['content_model_revision']}/LICENSE.md . Веса модели в комплект сдачи не включаются.
Картина - Хокусай, около 1830-1832, источник Wikimedia Commons; конкретная цифровая копия: {p['style_url']}. Использована современная перегравированная копия по Хокусаю (авторы копии неизвестны), указанная Commons как репродукция произведения в общественном достоянии. Это другая цифровая копия, чем в демонстрации преподавателя. Страница выбранного файла приведена в sources.md. Входные файлы и их SHA-256 сохранены, чтобы результат не зависел от обновления внешних ссылок.

## Ход работы
Подготовлена одна назначенная пара. До измерений VGG загружена в память. Выполнены L.run для A, B и повтор A; сохранены метрики, история потерь и изображения. Метрики A и B измеряются по одинаковому набору признаков независимо от слоя, использованного в оптимизации. Число вызовов closure может превышать 40 из-за линейного поиска.
'''
text=intro+'\n## Результаты\n\n'+'\n'.join('| '+' | '.join(row)+' |' for row in [rows[0],['---']*6]+rows[1:])+'\n\n'
text+='SHA-256 пикселей A: '+res['A']['pixel_sha256_full']+'\n\nПовтор A: '+res['A_repeat']['pixel_sha256_full']+'\n\nСовпадение: '+str(res['A']['pixel_sha256_full']==res['A_repeat']['pixel_sha256_full'])+'.\n\n'
for tag in ['A','B','A_repeat']: text+=f"{tag}: вызовов closure {res[tag]['evals']}; первые потери {h[tag][0]}; последние {h[tag][-1]}. Порядок: содержание, стиль × 10000.\n\n"
text+='''## Выводы и просмотр
При переходе relu4_2 → relu2_2 SSIM вырос на 0.1358, content_dist - на 0.3052: оба изменения выше допуска 0.03. style_dist уменьшилась на 0.0181, ниже допуска; color_dist выросла на 0.0001, ниже допуска 0.005. Время A/B: 44.3/45.3 с (+2.3%), ниже принятого порога 30%; один замер не оценивает стабильность времени. Все заявленные гипотезы этого прогона согласуются с измерениями, повтор A идентичен.
На листе B лучше сохраняет чёткие края механической руки, разделение деталей и исходные цветовые заливки. В A сильнее проявляются волнистые текстуры на руке и фоне, они частично нарушают контуры. Палитра в обоих режимах остаётся сине-оранжевой; для данного веса содержания цвет картины не доминирует. В A заметнее мелкие рябь и мазки, в B результат ближе к исходной афише. Для читаемой технической афиши в этой паре предпочтителен B.

## Анализ и ограничения
Рост SSIM следует оценивать как сохранность локальной структуры. content_dist измеряется на relu4_2 даже при оптимизации по relu2_2, поэтому рост этой метрики может сопровождать более точное сохранение краёв. style_dist отражает корреляции каналов VGG, а color_dist - только средние цветности I и Q. Ни одна из метрик не заменяет просмотр. Одна пара и один размер не позволяют перенести вывод на все изображения; время зависит от процессора и числа вызовов оптимизатора.

## Комплект сдачи
Выполненный ноутбук notebooks/LR14_3.ipynb, изображения и JSON в artifacts, PDF и Markdown отчёта, исходники, ответы на вопросы и архив ЛР14_Вариант_3_Сдача.zip. Результаты преподавателя находятся отдельно в reference и не являются измерениями этого прогона.
'''
(r/'reports/ЛР14_Вариант_3_Отчёт.md').write_text(text)
pdfmetrics.registerFont(TTFont('Arial','/System/Library/Fonts/Supplemental/Arial.ttf'))
styles=getSampleStyleSheet(); st=ParagraphStyle('ru',fontName='Arial',fontSize=10,leading=14,spaceAfter=8); title=ParagraphStyle('title',parent=st,fontSize=18,leading=23,spaceAfter=18)
story=[]
for para in text.split('\n\n'):
 if para.startswith(('## Результаты','## Выводы')): story.append(PageBreak())
 if para.startswith('| '):
  tab=Table(rows,colWidths=[100,65,65,65,60,95]);tab.setStyle(TableStyle([('FONTNAME',(0,0),(-1,-1),'Arial'),('FONTSIZE',(0,0),(-1,-1),9),('GRID',(0,0),(-1,-1),.3,colors.grey),('BACKGROUND',(0,0),(-1,0),colors.HexColor('#dce9f5')),('BOTTOMPADDING',(0,0),(-1,-1),7)]));story.extend([tab,Spacer(1,12)]); continue
 story.append(Paragraph(html.escape(para.lstrip('# ')).replace('\n','<br/>'),title if para.startswith('# ') else st))
 if para.startswith('## Результаты'): story.append(Image(str(a/'comparison.png'),width=490,height=138))
SimpleDocTemplate(str(r/'output/pdf/ЛР14_Вариант_3_Отчёт.pdf'),leftMargin=48,rightMargin=48,topMargin=45,bottomMargin=45).build(story)
