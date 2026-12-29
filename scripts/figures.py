"""Draw vector figures from the aggregate evidence and the published time protocol."""
from datetime import date
from io import BytesIO
from tempfile import NamedTemporaryFile
from pathlib import Path
import numpy as np
import matplotlib as mpl
mpl.use('Agg')
from matplotlib import pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch, Rectangle
from matplotlib.ticker import PercentFormatter
from evidence import ROOT, data, one, rows, FREQ, CH

OUT = ROOT/'figures'
OUT.mkdir(exist_ok=True)
INK, BLUE, TEAL, RUST = '#203645', '#235988', '#007769', '#AE461B'
MUTE, GRID, PAPER = '#566774', '#D5DEE2', '#F1F4F6'
mpl.rcParams.update({
    'pdf.fonttype':42,'ps.fonttype':42,'font.family':'DejaVu Sans',
    'font.size':8,'text.color':INK,'axes.labelcolor':INK,'axes.edgecolor':GRID,
    'axes.titlelocation':'left','axes.titleweight':'bold','axes.titlesize':8.6,
    'axes.labelsize':8,'axes.linewidth':.6,'axes.axisbelow':True,
    'axes.spines.top':False,'axes.spines.right':False,'axes.spines.left':False,
    'xtick.labelsize':7.5,'ytick.labelsize':7.5,'xtick.color':INK,'ytick.color':INK,
    'xtick.major.size':0,'ytick.major.size':0,'xtick.major.pad':4,'ytick.major.pad':4,
    'legend.frameon':False,'legend.fontsize':7.6,'legend.handletextpad':.55,
    'legend.columnspacing':1.3,'grid.color':GRID,'grid.linewidth':.55,
    'lines.linewidth':1.5,'lines.solid_capstyle':'round','savefig.facecolor':'white',
})
def export(fig, name):
    buf=BytesIO()
    fig.savefig(buf, format='pdf', metadata={'Title':name, 'Author':'Ujjwal Chowdhury',
                                            'CreationDate':None,'ModDate':None})
    plt.close(fig)
    # Publish a complete file at once, including on synchronized filesystems.
    content=buf.getvalue()
    assert content.startswith(b'%PDF-') and content.rstrip().endswith(b'%%EOF')
    dest=OUT/(name+'.pdf')
    if dest.exists() and dest.read_bytes()==content:
        return
    with NamedTemporaryFile(dir=OUT,delete=False) as tmp:
        tmp.write(content)
    f=Path(tmp.name)
    f.chmod(0o644)
    f.replace(dest)

def examples():
    """Draw one training series from each of six panels, picked by the rule in the data file."""
    info={'A':('Beverage sales','Texas county, USD million per month',1e6,[0,1,2],(2015,2023,4)),
          'B':('Payroll','Delaware school district, USD million per month',1e6,[0,1,2],(2011,2023,4)),
          'C':('Unemployment withdrawals','Oklahoma, USD million per week',1e6,[0,40,80],(2002,2020,6)),
          'D':('Small business loans','New Hampshire, approvals per week',1,[0,30,60],(1995,2019,8)),
          'E':('Bank deposits','Canadian bank, CAD billion at month end',1e6,[0,3,6],(2013,2022,3)),
          'F':('Client payments','Portfolio of 30 bank clients, count per week',1,[0,200,400],None)}
    fig,axes=plt.subplots(3,2,figsize=(6,4.35))
    fig.subplots_adjust(left=.052,right=.985,bottom=.052,top=.914,hspace=.79,wspace=.17)
    for a,(label,e) in zip(axes.flat,data('example_series.json')['series'].items()):
        title,unit,scale,ticks,years=info[label]
        y=np.array(e['values'],dtype=float)/scale
        if e['panel'].endswith('_weekly'):
            x=np.datetime64(e['first'])+7*np.arange(len(y))
        else:
            x=(np.datetime64(e['first'][:7])+np.arange(len(y))).astype('datetime64[D]')
        assert str(x[-1])==e['last']
        a.axvspan(x[-32],x[-1],color='#DCE7F0',lw=0,zorder=0)
        a.plot(x,y,color=BLUE,lw=.55 if len(y)>1000 else 1.1)
        a.set_title(label+'   '+title,pad=14)
        a.text(0,1.045,unit,transform=a.transAxes,fontsize=7.2,color=MUTE)
        a.set(xlim=(x[0],x[-1]),ylim=(0,1.06*max(y.max(),ticks[-1])),yticks=ticks)
        a.grid(axis='y')
        if years:
            first,last,step=years
            a.set_xticks([np.datetime64(str(v)) for v in range(first,last+1,step)],range(first,last+1,step))
        else:
            a.set_xticks([np.datetime64(v) for v in ('2021-07','2022-01','2022-07')],
                         ['Jul 2021','Jan 2022','Jul 2022'])
    export(fig,'examples')

def bank_calendar():
    fig, ax = plt.subplots(figsize=(6,2.05))
    fig.subplots_adjust(left=.229,right=.97,bottom=.23,top=.8)
    ax.set(xlim=(.5,103.5), ylim=(-.6,3.52))
    ax.spines['bottom'].set_visible(False)
    def rect(lo,hi,row,col):
        ax.add_patch(Rectangle((lo-.5,row-.30),hi-lo+1,.60,
                               facecolor=col,edgecolor='white',lw=.55,zorder=2))
    train, hist, early, eval_ = '#8B9BAB', BLUE, '#DB9345', TEAL
    for y in range(4):
        rect(1,103,y,PAPER)
    rect(65,103,3,train)
    for y,x1,x2 in [(2,1,32),(1,40,71),(0,8,71)]:
        rect(x1,x2,y,hist)
        rect(x2+1,x2+4,y,early)
        rect(x2+5,x2+32,y,eval_)
        for x,t in [((x1+x2)/2, str(x2-x1+1)+' wk'),(x2+18.5,'28 wk')]:
            ax.text(x,y,t,ha='center',va='center',color='white',fontsize=7.3,fontweight='bold')
    ax.text(84,3,'Weeks 65–103',ha='center',va='center',color='white',fontsize=7.5,fontweight='bold')
    ax.set_yticks([3,2,1,0],['Training targets','Earlier period','Later, short','Later, long'])
    ax.set_xticks([])
    for x,label in [(.5,'Jan 2021'),(32.5,'18 Aug 2021'),(64.5,'30 Mar 2022'),(103.5,'Dec 2022')]:
        ax.vlines(x,-.46,3.44,color='#97A5AF',zorder=1,linewidth=.8,ls=':')
        ax.text(x,-.7,label,ha='left' if x==.5 else 'right' if x==103.5 else 'center',
                fontsize=7.4,va='top')
    fig.legend(handles=[Patch(fc=c,label=s) for c,s in [(train,'Eligible for fitting'),
                (hist,'History'),(early,'Leads 1–4'),(eval_,'Leads 5–32')]],
                loc='upper center',bbox_to_anchor=(.51,.99),ncol=4,handlelength=1.2)
    export(fig,'bank-calendar')

def dates():
    fig,(a,b)=plt.subplots(1,2,figsize=(6,2.6))
    fig.subplots_adjust(left=.075,right=.97,bottom=.31,top=.84,wspace=.31)
    lag=data('dates_lag_correlation')
    x=np.array([int(r['days_apart']) for r in lag])
    y=np.array([float(r['correlation']) for r in lag])
    a.set(xticks=[1,10,20,30,41,50,60],xlim=(0,61),ylim=(-.55,.32),
          yticks=[-.4,-.2,0,.2],xlabel='Lag in days')
    a.set_title('A   Changes in daily counts')
    a.grid(axis='y')
    a.axhline(0,color=MUTE,lw=.7)
    a.vlines(x,0,y,color=np.where(x==41,RUST,BLUE),lw=1.25)
    a.scatter([41],[y[x==41][0]],s=12,color=RUST,zorder=3)
    a.text(38,-.47,'−0.483',ha='right',va='center',fontsize=8,color=RUST,fontweight='bold')
    b.set(xlim=(10.5,30.5),ylim=(0,.79),xticks=[11,15,20,25,30],yticks=[0,.2,.4,.6],
          xlabel='Half-width in days')
    b.grid(axis='y')
    b.set_title('B   Calendar fit (R²)')
    for key,name,color,style in [
        ('uniform','Uniform',BLUE,'-'),('triangular','Triangular',RUST,'--'),
        ('hann','Hann',TEAL,':'),('gaussian_2sigma','Gaussian (2σ)','#805A88','-.'),
        ('gaussian_3sigma','Gaussian (3σ)','#5B626A',(0,(4,2,1,2,1,2)))]:
        dat=rows('date_shift_kernels',target='payments',period='all_2021_2022',kernel=key)
        xx=[int(r['half_width']) for r in dat]
        yy=[float(r['r2_nnls_linear']) for r in dat]
        b.plot(xx,yy,label=name,lw=1.65 if key=='uniform' else 1.05,linestyle=style,color=color,
               marker='o' if key=='uniform' else None,ms=2.4,zorder=6 if key=='uniform' else 3)
    b.scatter([20],[.704],s=18,color=BLUE,zorder=8)
    b.text(21.5,.72,'0.704',ha='left',va='center',color=BLUE,fontsize=8,fontweight='bold')
    fig.legend(*b.get_legend_handles_labels(),bbox_to_anchor=(.5,.006),loc='lower center',
               ncol=5,handlelength=1.55,columnspacing=1.05,fontsize=7.15)
    export(fig,'date-diagnostics')

def coverage():
    titles={'texas_bars':'Texas sales','texas_sales_tax':'Texas tax','delaware_payments':'Delaware',
            'us_unemployment':'US unemployment','us_504_loans':'SBA 504',
            'us_7a_loans':'SBA 7(a)','us_7a_losses':'SBA credit events',
            'australia_banks':'Australia','canada_banks':'Canada','los_angeles_payments':'Los Angeles'}
    fig,axes=plt.subplots(1,2,figsize=(6,2.6))
    fig.subplots_adjust(left=.19,right=.968,bottom=.167,top=.84,wspace=.82)
    for i,(a,f) in enumerate(zip(axes,FREQ)):
        gg=sorted(rows('public_horizon_by_family',part='test',freq=f,first=1,last=32),
                  key=lambda r:float(r['coverage80']),reverse=True)
        n=len(gg)
        a.set_title('Monthly' if i==0 else 'Weekly')
        a.set(xlim=(20,110),ylim=(-.62,n-.38))
        a.set_xticks([20,40,60,80,100])
        a.xaxis.set_major_formatter(PercentFormatter(100,decimals=0))
        a.set_yticks(range(n),[titles[r['family']] for r in gg])
        a.grid(axis='x')
        a.axvline(80,color=MUTE,lw=1.05,ls='--')
        for j,r in enumerate(gg):
            v=100*float(r['coverage80'])
            col=RUST if v<80 else BLUE
            a.hlines(j,min(80,v),max(v,80),lw=1.4,color=col)
            a.scatter(v,j,color=col,s=15,marker='o' if v>=80 else 's',zorder=3)
            a.text(v-3.5 if v<80 and v>37 else v+3.6,j,f'{v:.1f}',fontsize=7.2,color=col,
                   ha='right' if v<80 and v>37 else 'left',va='center',
                   bbox={'pad':.45,'facecolor':'white','edgecolor':'none'})
    export(fig,'public-coverage')

def payroll():
    fig,axes=plt.subplots(2,1,figsize=(6,3.27),sharex=True)
    fig.subplots_adjust(left=.111,right=.97,bottom=.114,top=.79,hspace=.54)
    labels=['A   Target payday count, no month indicators','B   Four payday counts and target-month indicators']
    for i,(a,s) in enumerate(zip(axes,('audit_no_season_raw','season_paired_cal'))):
        p=sorted(rows('monthly_calendar_by_date_specs',field='paydays',spec=s),
                 key=lambda r:int(r['offset']))
        assert len(p)==32
        x=np.arange(len(p))
        a.set_title(labels[i])
        a.set(xlim=(-.65,31.64),ylim=(0,.48),yticks=[0,.2,.4])
        a.grid(axis='y')
        a.axvspan(-.5,.5,color='#E8EFF5',lw=0,zorder=0)
        a.plot(x,[float(r['base_mae']) for r in p],marker='o',ms=3,ls='--',color=RUST,
               label='Baseline',lw=1.1)
        a.plot(x,[float(r['field_mae']) for r in p],marker='s',ms=2.8,color=BLUE,
               label='With paydays',lw=1.4)
        idx=[0,5,10,15,20,25,31]
        a.set_xticks(idx,[date.fromisoformat(p[j]['target_date']).strftime('%b %Y') for j in idx])
    fig.text(.013,.46,'Mean absolute error',va='center',ha='left',rotation=90)
    fig.legend(*axes[0].get_legend_handles_labels(),loc='upper center',
               bbox_to_anchor=(.52,1.012),ncol=2)
    export(fig,'payroll')

def common_scale():
    fig,axes=plt.subplots(1,2,figsize=(6,2.27),sharey=True)
    fig.subplots_adjust(left=.152,right=.97,bottom=.245,top=.71,wspace=.18)
    bands=['30 or more','10 to 30','3 to 10','1 to 3']
    for a,ch in zip(axes,CH):
        a.set(title='Payments' if ch=='payments' else 'Turnover',xlim=(-12,18),ylim=(-.5,3.5))
        a.set_yticks(range(4),['≥30','10 to <30','3 to <10','1 to <3'])
        a.set_xticks([-10,-5,0,5,10,15])
        a.grid(axis='x')
        a.axvline(0,color=MUTE,lw=.85)
        for j,s in enumerate(bands):
            r=one('bank_matched_history',channel=ch,payments_per_week=s,first=5,last=32)
            own,fixed,lb,ub=[-100*float(r[k]) for k in ('original_gain','fixed32_gain','upper','lower')]
            a.hlines(j,own,fixed,lw=1.05,color='#95A7B2')
            a.scatter(own,j,s=18,color=BLUE,zorder=3)
            a.errorbar(fixed,j,xerr=[[fixed-lb],[ub-fixed]],fmt='s',color=RUST,lw=1.35,ms=4,capsize=2.5)
    fig.text(.55,.023,'Change in loss with 64 weeks of history (%)',ha='center')
    fig.legend(handles=[Line2D([],[],marker='o',ms=4,color=BLUE,ls='',label='Own scale'),
                        Line2D([],[],marker='s',ms=4,color=RUST,label='Common 32-week scale, 95% interval')],
               loc='upper center',bbox_to_anchor=(.51,1.008),ncol=2)
    export(fig,'history-scale')

if __name__=='__main__':
    examples()
    bank_calendar()
    dates()
    coverage()
    payroll()
    common_scale()
    print('Wrote six vector figures.')

