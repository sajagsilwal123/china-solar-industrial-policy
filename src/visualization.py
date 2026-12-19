"""Three proposal figures: policy/production, corporate inputs, global share."""
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

BLUE='#215a8a';GREEN='#287a68';GREY='#687684';LIGHT='#e4e9ed'
POLICY_NAMES={
 'renewable_law_2005':'Renewable Energy Law',
 'golden_sun_2009':'Golden Sun demonstration support',
 'feed_in_tariff_2011':'National feed-in tariff framework',
 'industry_restructuring_2013':'PV industry restructuring measures',
 'solar_plan_2016':'13th Five-Year Solar Plan',
 'pv_adjustment_2018':'PV support adjustment (531)',
 'climate_commitment_2020':'Carbon peak / neutrality commitment',
 'grid_parity_2021':'New-project grid parity',
 'manufacturing_standards_2024':'PV manufacturing standards',
 'module_rebate_cut_2024':'PV export rebate: 13% to 9%',
 'pv_ip_protection_2025':'PV intellectual-property measures'}

def style():
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.spines.top':False,
        'axes.spines.right':False,'axes.titleweight':'bold','figure.facecolor':'white','axes.grid':False,'savefig.facecolor':'white'})

def policy_positions(root):
    p=pd.read_csv(Path(root)/'data/raw/manual/policy_events.csv',keep_default_na=False)
    p=p.loc[p.policy_id.isin(POLICY_NAMES)].copy()
    p['date_basis']=np.where(p.effective_on.ne(''),'effective','issued')
    p['marker_date']=pd.to_datetime(p.effective_on.where(p.effective_on.ne(''),p.issued_on))
    p=p.loc[p.marker_date.between('2000-01-01','2025-12-31')].sort_values('marker_date').reset_index(drop=True)
    p['number']=np.arange(1,len(p)+1)
    return p

def save(fig,root,name):
    fig.savefig(Path(root)/'outputs/figures'/name,dpi=300,bbox_inches='tight')
    plt.close(fig)

def policy_manufacturing(history,root):
    from cleaning import history_baseline,industry_year
    baseline=history_baseline(history,root)
    data=baseline.loc[baseline.variable.eq('china_module_production_gw')].sort_values('year')
    industry=industry_year(history,root)
    policies=policy_positions(root)
    fig=plt.figure(figsize=(13,10.5))
    grid=fig.add_gridspec(4,2,height_ratios=[3.3,.52,1.4,2.1],hspace=.33,wspace=.30)
    production=fig.add_subplot(grid[0,:]);band=fig.add_subplot(grid[1,:],sharex=production)
    key=fig.add_subplot(grid[2,:]);key.axis('off')
    cumulative=fig.add_subplot(grid[3,0]);additions=fig.add_subplot(grid[3,1])
    dates=pd.to_datetime(data.year.astype(str)+'-07-01')
    exact=data.relation.eq('eq');approx=data.relation.eq('approx');bound=data.relation.eq('gt')
    production.bar(dates[exact],data.loc[exact,'value'],width=255,color=BLUE,zorder=2)
    production.bar(dates[approx],data.loc[approx,'value'],width=255,color=BLUE,alpha=.55,hatch='//',zorder=2)
    if bound.any():production.scatter(dates[bound],data.loc[bound,'value'],marker='^',s=60,facecolors='white',edgecolors=BLUE,zorder=4)
    for date,row in zip(dates,data.itertuples()):
        if row.year in [2001,2007,2010,2015,2020,2023,2024,2025]:
            prefix={'gt':'>','approx':'≈'}.get(row.relation,'')
            production.annotate(prefix+f'{row.value:g}',(date,max(row.value,4)),xytext=(0,5),textcoords='offset points',ha='center',fontsize=9,color=BLUE,weight='semibold',zorder=5)
    production.set_title('A. Annual solar module production in China',loc='left',fontsize=13,pad=10)
    production.set_ylabel('GW of modules produced');production.set_ylim(0,data.value.max()*1.15)
    production.text(.012,.93,'No observation for 2000',transform=production.transAxes,fontsize=9,color=GREY)
    production.grid(axis='y',alpha=.16);production.set_axisbelow(True)
    for p in policies.itertuples():
        production.axvline(p.marker_date,color=GREY,alpha=.40,lw=.8,ls=':',zorder=1)
        y=[.78,.40,.02][(p.number-1)%3]
        band.axvline(p.marker_date,color=GREY,alpha=.30,lw=.7,ls=':')
        band.scatter([p.marker_date],[y],s=176,color=GREEN,zorder=3,clip_on=False)
        band.text(p.marker_date,y,str(p.number),ha='center',va='center',color='white',weight='bold',fontsize=8,zorder=4)
    band.set_ylim(-.25,1.06);band.set_yticks([])
    for spine in band.spines.values():spine.set_visible(False)
    band.set_xticks(pd.to_datetime([f'{y}-07-01' for y in [*range(2000,2025,2),2025]]));band.xaxis.set_major_formatter(mdates.DateFormatter('%Y'))
    band.set_xlim(pd.Timestamp('1999-10-01'),pd.Timestamp('2026-04-01'))
    band.tick_params(axis='x',length=0,pad=7)
    production.tick_params(axis='x',bottom=False,labelbottom=False)
    for i,p in enumerate(policies.itertuples()):
        column=i//4;row=i%4;date=p.marker_date.strftime('%d %b %Y')
        key.text(column/3,.98-row*.25,f'{p.number}. {POLICY_NAMES[p.policy_id]}\n    {date} ({p.date_basis})',transform=key.transAxes,ha='left',va='top',fontsize=9,linespacing=1.18)
    for ax,fields,title,ylabel in [(cumulative,('china_solar_installed_capacity_gw','global_solar_installed_capacity_gw'),'B. Cumulative installed solar PV capacity','GW installed'),(additions,('china_solar_net_additions_gw','global_solar_net_additions_gw'),'C. Annual net solar PV capacity additions','GW added (net)')]:
        for field,color,label in zip(fields,[BLUE,GREEN],['China','World']):
            ax.plot(industry.year,industry[field],color=color,lw=2,marker='o',ms=2.8,label=label)
            last=industry.iloc[-1]
            ax.annotate(f'{last[field]:,.0f}',(last.year,last[field]),xytext=(5,0),textcoords='offset points',va='center',fontsize=9,color=color,weight='bold')
        ax.set_title(title,loc='left',fontsize=11,pad=7);ax.set_ylabel(ylabel);ax.set_ylim(bottom=0)
        ax.set_xlim(2000,2027);ax.set_xticks([2000,2005,2010,2015,2020,2025]);ax.grid(axis='y',alpha=.16);ax.legend(frameon=False,loc='upper left',fontsize=9)
    fig.suptitle('China’s solar expansion and industrial policy | 2000–2025',fontsize=17,weight='bold',y=.97)
    fig.subplots_adjust(top=.92,bottom=.095,left=.08,right=.97)
    fig.text(.08,.023,'Sources: IEA PVPS annual, national survey and Trends reports (one selected national output per year); IRENASTAT 2026 H2, all grid connections.\n'
        'World includes China and sums reported country/area values; missing entries are not imputed. Net additions are year-end stock differences (2000 unavailable).\n'
        'Policy markers use effective dates where verified, otherwise issuance dates. Timing is descriptive, not evidence of causal policy effects.',fontsize=8.5,color=GREY,linespacing=1.35)
    save(fig,root,'01_policy_and_manufacturing.png')

def subsidy_rd_history(cohort,root):
    fig,axes=plt.subplots(2,1,figsize=(11.5,7.5),sharex=True)
    axes[0].plot(cohort.fiscal_year,cohort.grants_rmb/1e9,color=BLUE,marker='o',label='Recognized government grants')
    axes[0].plot(cohort.fiscal_year,cohort.rd_rmb/1e9,color=GREEN,marker='o',label='Total R&D investment')
    axes[0].set_ylabel('Nominal RMB billion');axes[0].set_title('A. Reported funding and R&D inputs: fixed issuer cohort',loc='left',fontsize=12)
    axes[1].plot(cohort.fiscal_year,cohort.median_sub_pct,color=BLUE,marker='o',label='Median grants / revenue')
    axes[1].plot(cohort.fiscal_year,cohort.median_rdi_pct,color=GREEN,marker='o',label='Median total R&D / revenue')
    axes[1].set_ylabel('% of operating revenue');axes[1].set_title('B. Within-cohort funding and R&D intensities',loc='left',fontsize=12)
    for ax in axes:ax.set_ylim(bottom=0);ax.grid(axis='y',alpha=.18);ax.legend(frameon=False,fontsize=9,loc='upper left')
    axes[1].set_xticks(cohort.fiscal_year);axes[1].set_xlim(2015.7,2025.3)
    fig.suptitle('Observed manufacturers: fiscal support and R&D, 2016–2025',fontsize=15,weight='bold')
    fig.tight_layout(rect=(.02,.15,.98,.95))
    fig.text(.08,.035,'Sources: reconciled issuer annual-report inputs. Fixed cohort: Eging PV, GCL System Integration, LONGi and Risen (four firms each year).\n'
        'Recognized grants are not cash receipts or total policy support. R&D is an input, not innovation output.\n'
        'These are consolidated-company nominal totals and medians, not Chinese industry totals. Consolidation and reporting changes remain qualifications.',
        fontsize=8,color=GREY,linespacing=1.4)
    save(fig,root,'02_subsidies_and_rd.png')

def manufacturing_share(shares,history,root):
    from cleaning import history_baseline
    prices=history_baseline(history,root).query("variable == 'module_price_cny_per_watt'").set_index('year').reindex(range(2010,2026))
    fig,axes=plt.subplots(2,1,figsize=(12,8),sharex=True)
    ax=axes[0]
    ax.bar(shares.year,shares.share_pct,color=BLUE,width=.74)
    for row in shares.itertuples():
        ax.annotate(f'{row.share_pct:.1f}%',(row.year,row.share_pct),xytext=(0,5),textcoords='offset points',ha='center',fontsize=8,color=BLUE,weight='semibold')
    ax.set_ylim(0,100);ax.set_yticks([0,20,40,60,80,100]);ax.set_ylabel('Share of world output (%)')
    ax.set_title('A. China’s share of global module production',loc='left',fontsize=12);ax.tick_params(axis='x',labelbottom=True,labelsize=9)
    ax=axes[1]
    ax.plot(prices.index,prices.point_value,color=BLUE,marker='o',ms=4,lw=2)
    for y in [2010,2017,2020,2021,2023,2025]:
        v=prices.loc[y,'point_value'];ax.annotate(f'{v:.2f}',(y,v),xytext=(0,8),textcoords='offset points',ha='center',fontsize=9,color=BLUE,weight='semibold')
    ax.set_title('B. Typical solar module selling price in China',loc='left',fontsize=12)
    ax.set_ylabel('Nominal RMB per watt');ax.set_ylim(0,12.6)
    ax.set_xticks(range(2010,2026));ax.set_xlim(2009.5,2025.5)
    for ax in axes:ax.grid(axis='y',alpha=.17);ax.set_axisbelow(True)
    fig.suptitle('Manufacturing globalization and module prices',fontsize=16,weight='bold',y=.98)
    fig.tight_layout(rect=(.025,.13,.99,.94),h_pad=1.9)
    fig.text(.08,.025,'Sources: IEA PVPS annual, national survey and Trends reports. Shares are from matched source-year China/world output pairs; blanks are unavailable or incompatible.\n'
        '2024 share uses 627/726 GW from the same report; the national survey gives 627.5 GW. No compatible matched 2025 share was verified.\n'
        'Prices refer to the reported typical standard crystalline-silicon module, not a volume-weighted annual average; tax basis and quote timing are unspecified.',fontsize=8.5,color=GREY,linespacing=1.45)
    save(fig,root,'03_global_manufacturing_share.png')

def data_coverage(frame,sample,root):
    """Supplementary sample composition; never a primary economic result."""
    from matplotlib.colors import ListedColormap
    years=list(range(2014,2026));firms=frame[['firm_id','firm_name']].drop_duplicates().sort_values('firm_name')
    matrix=np.zeros((len(firms),len(years)),dtype=int)
    for i,firm in enumerate(firms.itertuples()):
        for row in frame.loc[frame.firm_id.eq(firm.firm_id)].itertuples():
            if row.fiscal_year not in years:continue
            column=years.index(row.fiscal_year);matrix[i,column]=1
            if row.preferred_sample_eligible and row.financial_scope_reviewed and row.grant_scope_reviewed and pd.notna(row.rdi_pct):matrix[i,column]=2
            if ((sample.firm_id==firm.firm_id)&(sample.fiscal_year==row.fiscal_year)).any():matrix[i,column]=3
    colors=['#f0f2f4','#c0c7cf','#8cbcb1',BLUE]
    fig,ax=plt.subplots(figsize=(10,6));ax.imshow(matrix,aspect='auto',cmap=ListedColormap(colors),vmin=-.5,vmax=3.5)
    ax.set_xticks(range(len(years)),years,rotation=45);ax.set_yticks(range(len(firms)),firms.firm_name)
    ax.set_title('Supplement: source-backed firm-years and the actual Model 1 sample',fontsize=12)
    fig.legend(handles=[Patch(color=c,label=label) for c,label in zip(colors,['No recovered cell','Recovered cell; excluded or unresolved','Eligible reviewed financial/R&D year','Model 1 complete case'])],loc='lower center',ncol=2,frameon=False,fontsize=8)
    fig.tight_layout(rect=(0,.10,1,1));fig.savefig(Path(root)/'outputs/diagnostics/data_coverage.png',dpi=300,bbox_inches='tight');plt.close(fig)

def make_figures(history,cohort,shares,root,frame,sample,refresh_corporate=True):
    style();policy_manufacturing(history,root);manufacturing_share(shares,history,root)
    if refresh_corporate or not (Path(root)/'outputs/figures/02_subsidies_and_rd.png').exists():subsidy_rd_history(cohort,root)
    if refresh_corporate or not (Path(root)/'outputs/diagnostics/data_coverage.png').exists():data_coverage(frame,sample,root)
