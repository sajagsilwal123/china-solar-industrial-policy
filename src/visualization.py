"""Five proposal figures built from reviewed source observations."""
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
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
    path=Path(root)/'data/processed/policy_events.csv'
    if not path.exists():path=Path(root)/'data/raw/manual/policy_events.csv'
    p=pd.read_csv(path,keep_default_na=False)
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
    from cleaning import history_baseline
    baseline=history_baseline(history)
    data=baseline.loc[baseline.variable.eq('china_module_production_gw')].sort_values('year')
    policies=policy_positions(root)
    fig=plt.figure(figsize=(12.6,8.6))
    grid=fig.add_gridspec(3,1,height_ratios=[3.2,.55,1.5],hspace=.15)
    production=fig.add_subplot(grid[0]);band=fig.add_subplot(grid[1],sharex=production)
    legend=fig.add_subplot(grid[2]);legend.axis('off')
    dates=pd.to_datetime(data.year.astype(str)+'-07-01')
    exact=data.relation.eq('eq');approx=data.relation.eq('approx');bound=data.relation.eq('gt')
    production.bar(dates[exact],data.loc[exact,'value'],width=270,color=BLUE,alpha=.9)
    production.bar(dates[approx],data.loc[approx,'value'],width=270,color=BLUE,alpha=.45,hatch='//',edgecolor=BLUE)
    production.bar(dates[bound],data.loc[bound,'value'],width=270,color=BLUE,alpha=.25,hatch='xx',edgecolor=BLUE)
    selected_years={2010,2015,2020,2022,2024,2025}
    for date,row in zip(dates,data.itertuples()):
        if row.relation=='gt' or row.year in selected_years or row.year==2018:
            flag='‡' if row.year==2018 else ('†' if row.year in [2024,2025] else '')
            production.annotate(('>' if row.relation=='gt' else '')+f'{row.value:g}{flag}',(date,row.value),xytext=(0,7),textcoords='offset points',ha='center',fontsize=9)
    production.set_title('A. Annual solar module output',loc='left',fontsize=12)
    production.set_ylabel('China module output (GW)');production.set_ylim(0,data.value.max()*1.16)
    production.legend(handles=[Patch(color=BLUE,label='Published value'),Patch(facecolor=BLUE,alpha=.45,hatch='//',label='Approximate value'),
        Patch(facecolor=BLUE,alpha=.25,hatch='xx',label='Lower bound; true output is higher')],loc='upper left',frameon=False,fontsize=8)
    production.grid(axis='y',alpha=.16);production.set_axisbelow(True)
    for p in policies.itertuples():production.axvline(p.marker_date,color=GREY,alpha=.38,lw=.7,ls=':')
    for p in policies.itertuples():
        y=[.76,.40,.08][(p.number-1)%3]
        band.axvline(p.marker_date,color=GREY,alpha=.3,lw=.7,ls=':')
        band.scatter([p.marker_date],[y],s=160,color=GREEN,zorder=3,clip_on=False)
        band.text(p.marker_date,y,str(p.number),ha='center',va='center',color='white',weight='bold',fontsize=8,zorder=4)
    band.set_ylim(-.15,1.05);band.set_yticks([])
    for spine in band.spines.values():spine.set_visible(False)
    band.xaxis.set_major_locator(mdates.YearLocator(5));band.xaxis.set_major_formatter(mdates.DateFormatter('%Y'))
    band.set_xlim(pd.Timestamp('2000-01-01'),pd.Timestamp('2026-01-15'))
    band.tick_params(axis='x',length=0,pad=8)
    production.tick_params(axis='x',bottom=False,labelbottom=False)
    for i,p in enumerate(policies.itertuples()):
        column=i//4;row=i%4;date=p.marker_date.strftime('%d %b %Y')
        legend.text(column/3,1-row*.24,f'{p.number}. {POLICY_NAMES[p.policy_id]}\n    {date} ({p.date_basis})',
            transform=legend.transAxes,ha='left',va='top',fontsize=8,linespacing=1.3)
    fig.suptitle('China solar PV: industrial policy and module manufacturing, 2000–2025',fontsize=15,weight='bold',y=.97)
    fig.subplots_adjust(top=.91,bottom=.08,left=.09,right=.98)
    fig.text(.09,.015,'Sources: IEA PVPS surveys and Trends, CPIA, NEA and MIIT; one preferred output reading per year. No 2000 output is reported.\n'
        '‡ 2018 uses Table 23 (85.7 GW), not conflicting prose (83.4 GW). † 2024–25 use the later national surveys; MIIT 588 GW (2024) and an earlier 620 GW estimate (2025) remain unresolved alternatives.\n'
        'Dots use verified effective dates where known, otherwise issue dates. Approximate values and lower bounds are marked; the chronology does not identify policy effects.',fontsize=7.7,color=GREY,linespacing=1.35)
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

def manufacturing_share(shares,root):
    fig,ax=plt.subplots(figsize=(10.6,6.3));x=np.arange(len(shares))
    ax.bar(x,shares.share_pct,color=BLUE,width=.6,label='China')
    ax.bar(x,100-shares.share_pct,bottom=shares.share_pct,color=LIGHT,width=.6,label='Rest of world')
    for i,row in enumerate(shares.itertuples()):
        ax.text(i,row.share_pct/2,f'{row.share_pct:.1f}%\n{row.china_gw:g} GW',ha='center',va='center',color='white',weight='bold',fontsize=11)
        ax.text(i,103,f'World: {row.world_gw:g} GW',ha='center',va='bottom',fontsize=9)
    ax.set_xticks(x,shares.year);ax.set_ylim(0,113);ax.set_yticks([0,20,40,60,80,100]);ax.set_ylabel('Share of global module production (%)')
    ax.legend(loc='lower center',bbox_to_anchor=(.5,1.02),ncol=2,frameon=False)
    ax.set_title("China's share of global module production",fontsize=14,pad=40)
    fig.tight_layout(rect=(.02,.18,.98,.94))
    fig.text(.08,.035,'Sources: matched national/world module-output figures from IEA PVPS NSR 2018, 2020 and 2021; Trends 2023; Fact Sheet 2025.\n'
        'Each bar uses one source, year and production definition; missing share years are not interpolated. Values are module production, not exports.\n'
        'The 2024 share uses 627/726 GW from the same fact sheet; the later national-survey output of 627.5 GW is retained separately.',fontsize=8,color=GREY,linespacing=1.4)
    save(fig,root,'03_manufacturing_globalization.png')

def solar_deployment(history,root):
    """Show preferred IRENA PV stocks and calculated year-on-year net changes."""
    fig,axes=plt.subplots(2,1,figsize=(11.8,8.2),sharex=True,gridspec_kw={'height_ratios':[1.2,1.7]})
    series=[('china_pv_irena_preferred',GREEN,'China'),('global_pv_irena_preferred',BLUE,'World')]
    for key,color,label in series:
        g=history.loc[history.series_id.eq(key)].sort_values('year')
        axes[0].plot(g.year,g.annual_net_change,color=color,marker='o',ms=3,lw=1.6,label=label)
        axes[1].plot(g.year,g.point_value,color=color,marker='o',ms=3,lw=1.6,label=label)
    for ax in axes:
        ax.grid(axis='y',alpha=.18);ax.set_axisbelow(True);ax.set_xlim(1999.5,2025.5)
    axes[0].set_title('A. Annual net capacity additions',loc='left',fontsize=12)
    axes[0].set_ylabel('GW');axes[0].legend(frameon=False,fontsize=8,ncol=2,loc='upper left')
    axes[1].set_title('B. Cumulative installed PV capacity',loc='left',fontsize=12)
    axes[1].set_ylabel('GW');axes[1].set_xlabel('Calendar year');axes[1].legend(frameon=False,fontsize=8,loc='upper left')
    axes[1].set_xticks(range(2000,2026,5))
    fig.suptitle('Solar PV deployment: annual net additions and installed capacity',fontsize=15,weight='bold')
    fig.tight_layout(rect=(.03,.14,.98,.93))
    fig.text(.08,.025,'Sources: IRENA only. China PV uses IRENASTAT (2000–2025); global PV uses IRENA 2016 data through 2015 and the 2026 revision from 2016.\n'
        'Global PV coverage begins in 2006; earlier IRENA world totals combine PV and solar thermal, while country records contain unreported values.\n'
        'Net additions are consecutive year-end stock changes, not gross installations. IRENA capacity is generally connected end-of-year net generating capacity.',fontsize=8,color=GREY,linespacing=1.35)
    save(fig,root,'04_solar_deployment.png')


def technology_prices(industry_year,root):
    """Keep technology shares, efficiency and one preferred module-price series in separate panels."""
    technology=industry_year.loc[industry_year.observation_status.eq('ACTUAL')].copy()
    prices=industry_year.loc[industry_year.series_id.eq('china_module_price_preferred')].copy().sort_values('year')
    fig,axes=plt.subplots(3,1,figsize=(11.8,10.2),gridspec_kw={'height_ratios':[1,1.1,1.35]})
    shares=technology.loc[technology.variable.eq('commercial_cell_technology_share_pct')]
    if len(shares):
        pivot=shares.pivot(index='year',columns='technology',values='value').fillna(0).sort_index()
        pivot.plot(kind='bar',stacked=True,ax=axes[0],width=.62,colormap='tab20')
        axes[0].set_ylabel('Share (%)');axes[0].set_ylim(0,100);axes[0].legend(frameon=False,fontsize=8,ncol=5,loc='upper center',bbox_to_anchor=(.5,1.42))
    axes[0].set_title('A. Commercial cell technology mix',loc='left',fontsize=11)
    efficiencies=technology.loc[technology.variable.eq('commercial_cell_efficiency_pct')]
    for name,g in efficiencies.groupby('technology'):
        axes[1].scatter(g.year,g.value,s=38,label=name,zorder=3)
    axes[1].set_title('B. Commercial cell efficiency',loc='left',fontsize=11)
    axes[1].set_ylabel('Efficiency (%)');axes[1].legend(frameon=False,fontsize=8,ncol=5,loc='upper left')
    axes[2].plot(prices.year,prices.value,color=BLUE,marker='o',ms=3,lw=1.7,label='Solar module selling price')
    axes[2].set_title('C. Solar module selling price',loc='left',fontsize=11)
    axes[2].set_ylabel('Nominal RMB per watt');axes[2].set_xlabel('Calendar year');axes[2].legend(frameon=False,fontsize=8,loc='upper right')
    for ax in axes:ax.grid(axis='y',alpha=.18);ax.set_axisbelow(True)
    axes[0].set_xticklabels([str(int(x)) for x in pivot.index],rotation=0) if len(shares) else None
    axes[2].set_xticks(range(2010,2026,2))
    fig.suptitle('Solar technology development and module prices',fontsize=15,weight='bold')
    fig.tight_layout(rect=(.03,.13,.98,.94))
    fig.text(.08,.025,'Technology values are reported commercial observations; laboratory results and forward roadmaps are excluded.\n'
        'Price: preferred annual survey values for standard crystalline-silicon modules, 2010–2025, in nominal RMB/W. Tax treatment is not specified consistently; no inflation adjustment is applied.',fontsize=8,color=GREY,linespacing=1.35)
    save(fig,root,'05_technology_and_prices.png')


def make_figures(history,cohort,shares,industry_year,root):
    style();policy_manufacturing(history,root);subsidy_rd_history(cohort,root)
    manufacturing_share(shares,root);solar_deployment(history,root);technology_prices(industry_year,root)
