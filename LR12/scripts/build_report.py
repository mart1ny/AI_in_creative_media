# -*- coding: utf-8 -*-
from pathlib import Path
import json,html
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer,Image,Table,TableStyle,KeepTogether
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib import colors
R=Path(__file__).resolve().parents[1];A=R/'artifacts';P=R/'reports';s=json.loads((A/'summary.json').read_text());ps=json.loads((A/'passport.json').read_text());rows=s['rows'];hist={n:json.loads((A/f'history_{n}_101.json').read_text()) for n in ['A','B']}
fig,axes=plt.subplots(2,2,figsize=(10,6))
for n in ['A','B']:
 for ax,k in zip(axes.flat,['d_real','d_fake','lg','ld']):ax.plot(np.arange(len(hist[n][k]))*10,hist[n][k],label=n);ax.set_title(k);ax.set_xlabel('step');ax.grid(alpha=.2);ax.legend()
fig.tight_layout();fig.savefig(A/'diagnostics.png',dpi=150);plt.close(fig)
TOL={'nn_psnr':.5,'coverage':.1,'diversity':.05}
def effect(row):
 m,ma,sd,mb,d,q,f=row
 if not f or abs(d)<=TOL.get(m,float('inf')):return 'эффект не найден'
 if m=='diversity':return 'ближе к 1' if abs(mb-1)<abs(ma-1) else 'дальше от 1'
 return 'помог' if d>0 else 'навредил'
cv=next(r for r in rows if r[0]=='coverage');nn=rows[0];dv=rows[2]
def last(n,k):return np.mean(hist[n][k][-10:])
sections=[]
def sec(t,v):sections.append((t,v))
sec('Лабораторная работа №12. Устойчивость обучения GAN','Власюк Данил Витальевич, Т26ИИКТ-МИК11. Вариант 3.\nДата собственного запуска (UTC): '+ps['started'])
sec('Цель, вариант и протокол','Проверить отказ GAN из-за высокой скорости обучения и влияние спектральной нормализации дискриминатора. Контекст1, фактор3.\n'+(R/'journal.md').read_text())
sec('Данные и конструкция','4096 обучающих и1024 тестовых сцен «диск»,32×32×3, синтетически порождённых lab07_lib.py. Генератор: z32→Linear64×4×4→ConvTranspose64/32/16/3, BatchNorm, ReLU, выход Sigmoid. D: Conv3/16/32/64, LeakyReLU0.2, Linear до логита. Adam beta=(0.9,0.999), lr обеих сетей0.002, batch64,1000пар обновлений, ненасыщающая потеря G. B отличается только sn=True: spectral_norm применяется к свёрткам и линейному слою D. Это нормирует матрицы весов, но само по себе не доказывает глобальную липшицевость всей сети.')
sec('Среда и ход работы','Запуск выполнен в Engee через Dia, версия26.11.2-H1. Python '+ps['python'].split()[0]+', torch '+ps['torch']+', numpy '+ps['numpy']+', CPU, '+str(ps['threads'])+'потока. Пять seed101–105. Команда из рабочей папки: python3 -u src/execute_lr12.py. Ноутбук выполнен после обучения и читает фактические журналы, а не имитирует обучение. Локально обучение не запускалось. Снимки и промежуточные метрики рассчитаны на100,300,700,1000 для A/B seed101; время callbacks вычтено из seconds. Данные и итоговая оценка в seconds не входят.')
sec('Измерение и критерий','Метрики рассчитаны по1024подделкам и1024тестовым сценам в пикселях. nn_psnr - средний PSNR до ближайшего тестового образца; coverage - доля тестовых сцен, в чей шар до20-го тестового соседа попала подделка; diversity - отношение средних попарных расстояний подделок и теста. PSNR не измеряет охват; diversity≈1 не гарантирует реалистичности. s_A - выборочное стандартное отклонение по пяти seed. При s_A=0 библиотека выводит ∞ для отношения даже при нулевой разности; решение требует ненулевой разности и практического допуска. |Δ|>2s_A - учебная эвристика, не p-value. Решение «помог» требует также превышения заранее записанного допуска. Главная метрика coverage зафиксирована до запуска.')
sec('Результаты по пяти seed','Полные значения каждого запуска: artifacts/per_seed.json. В таблице приведены средние, разброс A и независимые признаки учебного и практического эффекта.')
sec('Диагностика отказа',f"На последних100шагах seed101: A D(real)={last('A','d_real'):.3f}, D(fake)={last('A','d_fake'):.3f}; B D(real)={last('B','d_real'):.3f}, D(fake)={last('B','d_fake'):.3f}. Потери G: A={last('A','lg'):.3f}, B={last('B','lg'):.3f}; D: A={last('A','ld'):.3f}, B={last('B','ld'):.3f}.\n"+('Заданные диагностические пороги H1 для разделения D выполнены.' if last('A','d_real')>.8 and last('A','d_fake')<.2 else 'Пороговая часть H1 о разделении D не выполнена полностью; нельзя объявлять её подтверждённой только по плохим образцам.')+f' Средний охват A={cv[1]:.4f}; условие H1 coverage<0.10 '+('выполнено.' if cv[1]<.1 else 'не выполнено.')+' Потери зависят от соперника и не заменяют метрики или доказательство исчезающего градиента. Нормы градиентов не измерялись, поэтому исчезновение градиента не утверждается.')
sec('Промежуточные метрики','Значения на снимках относятся только к seed101, а не к среднему пяти запусков. Оценки D и потери для снимка усреднены по последним десяти зарегистрированным точкам (100шагов).')
sec('Визуальное сравнение',(P/'visual_review.md').read_text())
sec('Решение по гипотезам и приёму',f'По главной метрике coverage: {effect(cv)}. Δ={cv[4]:+.4f}, 2s_A={2*cv[2]:.4f}, допуск0.10. По nn_psnr отдельно: {effect(nn)}; Δ={nn[4]:+.4f}дБ, допуск0.5дБ. H2 '+('подтвердилась.' if effect(cv)=='помог' else 'не подтвердилась.')+f' H3: Δdiversity={dv[4]:+.4f}, расстояние до1 A={abs(dv[1]-1):.4f}, B={abs(dv[3]-1):.4f}; требование улучшения более0.05 '+('выполнено.' if abs(dv[3]-1)<abs(dv[1]-1) and abs(dv[4])>.05 else 'не выполнено.')+' Смысл spectral_norm - ограничить резкость D; скорость оптимизаторов при этом остаётся завышенной, поэтому успех не гарантирован. Причинное объяснение ограничено наблюдаемыми оценками и метриками, механизм отдельно не доказан.')
reference=next(x for x in (R/'reference/results_30_summary.txt').read_text().splitlines() if x.startswith('3|'))
sec('Сопоставление с материалами преподавателя','Предоставленная сводка для варианта3:\n'+reference+'\nЭто справочный прогон преподавателя, не собственные измерения. Предоставленные demo12_sheet.png и demo12_fmt.txt относятся к варианту1 (сглаживание меток); они не использованы как листы спектральной нормализации. Числа могут отличаться из-за численной траектории и версии среды; сравнивать время между разными сеансами нельзя.')
sec('Ограничения и итог','Проверен один набор синтетических сцен, один неисправный режим, один приём и пять seed при1000шагах. Пиксельные метрики непригодны для общего вывода о естественных изображениях. Пять seed не гарантируют достаточную мощность; 2s не формальный тест значимости. Один и тот же номер seed не гарантирует одинаковое потребление случайных чисел при включении spectral_norm. Полный независимый повтор серии не выполнялся. Вывод ограничен данным режимом; универсальное превосходство приёма не заявляется. Цель - диагностировать отказ, применить вмешательство и оценить его на серии - выполнена.')
answers='''1. Уверенный D даёт высокую оценку реальным и близкую к0 подделкам. Значения около0.5 могут быть равновесием либо слабым D; нужны образцы и метрики.
2. Потеря G зависит от текущего D, может колебаться и иметь несопоставимый масштаб; диагноз требует D(real),D(fake),coverage и образцов.
3. Падение coverage при прежнем PSNR означает потерю охвата при сохранении правдоподобия отдельных картинок, возможен коллапс мод.
4. WGAN-GP заменяет BCE на разность оценок критика и штраф градиента, а также рецепт шагов и скоростей; это не только смена lr.
5. Одностороннее сглаживание снижает уверенность на реальных; поддельные сохраняют цель0, чтобы не поощрять их как реальные.
6. Завышенный шаг и переобучение на256сценах - разные причины; приём может не воздействовать на нужную причину.
7. При |Δ|≤2s_A по правилу работы записывается «эффект не найден при пяти seed», даже при одинаковом знаке разностей. Допуск проверяется отдельно.
8. Нужны пять seed обоих режимов, средние и разброс, одинаковые условия и заранее выбранные критерии.
9. Иначе эффект вмешательства смешивается с продолжительностью обучения. Снимки сравниваются на равных шагах.
10. Указать синтетическую сцену,1000шагов,5seed,пиксельные метрики,конкретный отказ и приём, среду, отсутствие универсального вывода и формального теста.'''
(P/'control_answers.md').write_text(answers);sec('Ответы для защиты',answers)
sec('Паспорт, источники и комплект','Полный паспорт с конфигурациями, версиями и SHA-256 исходного кода: artifacts/passport.json. Данные: собственные синтетические сцены из кода ЛР7; внешние изображения и веса не скачивались. Архив ЛР12_Вариант_3_Сдача.zip включает ноутбук, код, журналы, метрики, снимки, PDF/Markdown и контрольные суммы. На do.skif не отправлялось.\nМетодика: приложенные МУ ЛР12 и src.zip. Источник реализации spectral_norm: присланный lab11_lib.py; библиографическая основа в МУ - Miyato et al., arXiv:1802.05957. Код преподавателя не снабжён отдельной лицензией; синтетическое происхождение сцен не определяет лицензию кода.')
for name,file in [('Arial','Arial.ttf'),('Bold','Arial Bold.ttf')]:pdfmetrics.registerFont(TTFont(name,'/System/Library/Fonts/Supplemental/'+file))
b=ParagraphStyle('b',fontName='Arial',fontSize=10,leading=14,spaceAfter=8,allowWidows=0,allowOrphans=0);h=ParagraphStyle('h',parent=b,fontName='Bold',fontSize=15,leading=19,spaceBefore=12,keepWithNext=True);sm=ParagraphStyle('sm',parent=b,fontSize=7,leading=10)
flow=[];md=[]
def table(data):
 t=Table([[Paragraph(html.escape(str(v)),sm) for v in row] for row in data],repeatRows=1);t.setStyle(TableStyle([('GRID',(0,0),(-1,-1),.4,colors.grey),('BACKGROUND',(0,0),(-1,0),colors.HexColor('#e8eff5')),('VALIGN',(0,0),(-1,-1),'TOP'),('TOPPADDING',(0,0),(-1,-1),6),('BOTTOMPADDING',(0,0),(-1,-1),6)]));flow.extend([t,Spacer(1,10)])
 md.extend(['| '+' | '.join(map(str,row))+' |' for row in data[:1]]+['| '+' | '.join(['---']*len(data[0]))+' |']+['| '+' | '.join(map(str,row))+' |' for row in data[1:]])
for title,text in sections:
 flow.append(Paragraph(html.escape(title),h));md.extend(['## '+title,text])
 for para in text.split('\n'):flow.append(Paragraph(html.escape(para),b))
 if title=='Результаты по пяти seed':
  table([['Метрика','A','s_A','B','Δ','abs(d)/sA','>2s','>допуск']]+[[r[0]]+[f'{v:.4f}' for v in r[1:6]]+['да' if r[6] else 'нет',('да' if abs(r[4])>TOL[r[0]] else 'нет') if r[0] in TOL else '-'] for r in rows])
  flow.append(Image(str(A/'diagnostics.png'),width=480,height=288));md.append('![Диагностика](../artifacts/diagnostics.png)')
 if title=='Промежуточные метрики':
  data=[['Режим/шаг','PSNR','coverage','diversity','D(real)','D(fake)']]
  for n in ['A','B']:
   m=json.loads((A/f'snap_metrics_{n}.json').read_text())
   for st in [100,300,700,1000]:
    win=slice(max(0,st//10-10),st//10);v=m[str(st)];data.append([f'{n}/{st}',f"{v['nn_psnr']:.3f}",f"{v['coverage']:.4f}",f"{v['diversity']:.3f}",f"{np.mean(hist[n]['d_real'][win]):.3f}",f"{np.mean(hist[n]['d_fake'][win]):.3f}"])
  table(data)
  for n in ['A','B']:
   for st in [100,300,700,1000]:flow.append(KeepTogether([Paragraph(f'{n}, seed101, шаг{st}',sm),Image(str(A/f'{n}_s101_step{st}.png'),width=300,height=150)]))
 if title=='Визуальное сравнение':
  for n in ['A','B']:flow.append(KeepTogether([Paragraph(n+',32образца,seed101',b),Image(str(A/f'{n}_32.png'),width=420,height=210)]));md.append(f'![{n}](../artifacts/{n}_32.png)')
def footer(c,d):c.setFont('Arial',8);c.drawString(42,25,'ЛР12 · Вариант3 · Власюк Д. В.');c.drawRightString(552,25,str(d.page))
SimpleDocTemplate(str(R/'output/pdf/ЛР12_Вариант_3_Отчёт.pdf'),leftMargin=42,rightMargin=42,topMargin=36,bottomMargin=42).build(flow,onFirstPage=footer,onLaterPages=footer)
(P/'ЛР12_Вариант_3_Отчёт.md').write_text('\n\n'.join(md));print('Built PDF and Markdown')
