import pandas as pd
import matplotlib.pyplot as plt
import calendar, glob, os
import threading, itertools, sys, time
from pathlib import Path

#file location, to reproduce, adjust to where your csvs are located
src_dir = Path(r"C:/Users/John Mohmedi/Downloads/New folder")
out_dir = Path('.')

#rider colours
types_colors = {'casual': 'blue', 'member': 'orange'}

#spinner
def spinner():
    for ch in itertools.cycle('|/-\\'):
        sys.stdout.write(ch)
        sys.stdout.flush()
        time.sleep(0.1)
        sys.stdout.write('\b')

spin = threading.Thread(target=spinner)
spin.start()

#locate all files
pattern = str(src_dir / '**' / '*divvy-tripdata.csv')
files = [p for p in glob.glob(pattern, recursive=True) if not os.path.basename(p).startswith('._')]
print(f'found {len(files)} csv files.')

# read and merge
frames = [pd.read_csv(p) for p in files]
df = pd.concat(frames, ignore_index=True)

#standardise column names
cols = df.columns
col_map = {next(c for c in cols if 'ride_id' in c.lower()): 'ride_id', next(c for c in cols if any(k in c.lower() for k in ('rideable','bike'))): 'bike_type', next(c for c in cols if any(k in c.lower() for k in ('start_dat','start_at','started'))): 'start_time', next(c for c in cols if any(k in c.lower() for k in ('end_dat','end_at','ended'))): 'end_time', next(c for c in cols if any(k in c.lower() for k in ('member','casual'))): 'rider_type'}
df.rename(columns=col_map, inplace=True)

#date conversion and duration calculation
df['start_time'] = pd.to_datetime(df['start_time'], dayfirst=True, errors='coerce')
df['end_time']   = pd.to_datetime(df['end_time'],   dayfirst=True, errors='coerce')
df['duration']   = (df['end_time'] - df['start_time']).dt.total_seconds() / 60

#cleaning data
df.dropna(subset=['duration','rider_type','start_time'], inplace=True)
df = df[df['duration'].between(1, 1440)]

#add ordered weekday/month columns
weekdays = list(calendar.day_name)
months   = list(calendar.month_name)[1:]
df['weekday'] = pd.Categorical(df['start_time'].dt.day_name(), categories=weekdays, ordered=True)
df['month']   = pd.Categorical(df['start_time'].dt.month_name(), categories=months,   ordered=True)

def save_fig(fig, name):
    fig.tight_layout()
    fig.savefig(out_dir / name, dpi=150)

types = sorted(df['rider_type'].unique())

#1) overall ride distribution
counts = df['rider_type'].value_counts().sort_index()
fig, ax = plt.subplots()
ax.pie(counts.values, labels=counts.index, colors=[types_colors[t] for t in counts.index], autopct=lambda p: f"{int(p * counts.sum() / 100):,}\n({p:.1f}%)")
ax.set_title('Overall Ride Distribution by Rider Category, 2024')
save_fig(fig, '01_ride_distribution_pie.png')
plt.close(fig)

#2) average ride duration (bar)
avg_dur = df.groupby('rider_type')['duration'].mean().loc[types]
fig, ax = plt.subplots()
bars = ax.bar(types, avg_dur.values, color=[types_colors[t] for t in types])
ax.set_title('Average Ride Duration by Rider Category in minutes')
ax.set_xlabel('Rider Category')
ax.set_ylabel('Average Duration / Minute')
for b in bars:
    ax.text(b.get_x() + b.get_width()/2, b.get_height(), f"{b.get_height():.1f}",
            ha='center', va='bottom')
save_fig(fig, '02_avg_duration_bar.png')
plt.close(fig)

#3) monthly trip volume (line)
mtc = df.groupby(['month','rider_type'])['ride_id'].count().unstack(fill_value=0)
fig, ax = plt.subplots(figsize=(10,5))
for t in types:
    ax.plot(months, mtc[t].loc[months], marker='o', label=t, color=types_colors[t])
ax.set_title('Monthly Trip Volume in 2024')
ax.set_xlabel('Month')
ax.set_ylabel('Number of Rides')
ax.tick_params(axis='x', rotation=45)
ax.legend(title='Rider Category')
save_fig(fig, '03_monthly_trip_volume.png')
plt.close(fig)

#4) monthly average duration (line)
mad = df.groupby(['month','rider_type'])['duration'].mean().unstack(fill_value=0)
fig, ax = plt.subplots(figsize=(10,5))
for t in types:
    ax.plot(months, mad[t].loc[months], marker='o', label=t, color=types_colors[t])
ax.set_title('Monthly Average Ride Duration in 2024 in minutes')
ax.set_xlabel('Month')
ax.set_ylabel('Average Duration / Minute')
ax.tick_params(axis='x', rotation=45)
ax.legend(title='Rider Category')
save_fig(fig, '04_monthly_avg_duration.png')
plt.close(fig)

#5) weekly trip distribution (bar)
wtc = df.groupby(['weekday','rider_type'])['ride_id'].count().unstack(fill_value=0)
fig, ax = plt.subplots(figsize=(10,5))
bw = 0.35
idx = list(range(len(weekdays)))
ax.bar([i-bw/2 for i in idx], wtc['casual'].loc[weekdays], bw, label='Casual', color=types_colors['casual'])
ax.bar([i+bw/2 for i in idx], wtc['member'].loc[weekdays], bw, label='Member', color=types_colors['member'])
ax.set_title('Weekly Trip Distribution by Rider Category, 2024')
ax.set_xlabel('Day of Week')
ax.set_ylabel('Number of Rides')
ax.set_xticks(idx)
ax.set_xticklabels(weekdays)
ax.legend()
save_fig(fig, '05_weekday_trip_distribution.png')
plt.close(fig)

#6) weekly average duration (line)
wad = df.groupby(['weekday','rider_type'])['duration'].mean().unstack(fill_value=0)
fig, ax = plt.subplots(figsize=(10,5))
for t in types:
    ax.plot(weekdays, wad[t].loc[weekdays], marker='o', label=t, color=types_colors[t])
ax.set_title('Weekly Average Ride Duration by Rider Category in minutes')
ax.set_xlabel('Day of Week')
ax.set_ylabel('Average Duration / Minutes')
ax.legend(title='Rider Category')
save_fig(fig, '06_weekday_avg_duration.png')
plt.close(fig)

#7) bike type distribution (bar)
btc = df.groupby(['bike_type','rider_type'])['ride_id'].count().unstack(fill_value=0)
btypes = btc.index.tolist()
fig, ax = plt.subplots(figsize=(8,5))
ax.bar([i-bw/2 for i in range(len(btypes))], btc['casual'].loc[btypes], bw,
       label='Casual', color=types_colors['casual'])
ax.bar([i+bw/2 for i in range(len(btypes))], btc['member'].loc[btypes], bw,
       label='Member', color=types_colors['member'])
ax.set_title('Distribution of Bike Types by Rider Category, 2024')
ax.set_xlabel('Bike Type')
ax.set_ylabel('Number of Rides')
ax.set_xticks(range(len(btypes)))
ax.set_xticklabels(btypes)
ax.legend()
save_fig(fig, '07_bike_type_distribution.png')
plt.close(fig)
