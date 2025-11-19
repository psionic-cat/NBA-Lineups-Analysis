# imports
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from scipy.stats import norm
import scipy.stats as stats
import time
from nba_api.stats.endpoints import leaguedashlineups, playerdashboardbygeneralsplits, commonteamroster

# allows to see entire dataframe
pd.set_option('display.max_columns', None)
pd.set_option('display.max_rows', None)
pd.set_option('display.width', None)

# global parameters
season = '2024-25'
team_id = 1610612739 #Cavs #1610612742 #Mavs

# generates dict for a specific category
def access(category):
    return dict(zip(player_data['PLAYER'], player_data[category]))

# sets up roster with correctly formatted names
player_data = commonteamroster.CommonTeamRoster(
    team_id=team_id,
    season=season).get_data_frames()[0]
player_data[['FIRST_NAME', 'LAST_NAME']] = player_data['PLAYER'].str.split(' ', n=1, expand=True)
player_data['PLAYER'] = player_data['FIRST_NAME'].str[0] + '. ' + player_data['LAST_NAME']
player_data = player_data[['PLAYER', 'PLAYER_ID']]

# adds games played, minutes, and plus-minus to roster list
stats_list = []
for pid in player_data['PLAYER_ID']:
    stats_df = playerdashboardbygeneralsplits.PlayerDashboardByGeneralSplits(
        player_id=pid,
        season=season,
        season_type_playoffs='Regular Season',
        plus_minus='Y',
        per_mode_detailed='Per36'
    ).get_data_frames()[0][['GP', 'MIN', 'PLUS_MINUS']]
    stats_df['PLAYER_ID'] = pid
    stats_list.append(stats_df)
    time.sleep(0.5)
all_stats = pd.concat(stats_list, ignore_index=True)
player_data = pd.merge(player_data, all_stats, on='PLAYER_ID', how='left')

# find all two player line-ups
lineups = leaguedashlineups.LeagueDashLineups(
    group_quantity=5,#2,
    season=season,
    team_id_nullable=team_id,
    per_mode_detailed='Per36',
    season_type_all_star='Regular Season'
).get_data_frames()[0]

# only include valuable data
desired_columns = ['GROUP_NAME', 'GP', 'MIN', 'PLUS_MINUS']
lineups = lineups[desired_columns]

# separate players for easier indexing
lineups[['PLAYER_1', 'PLAYER_2', 'PLAYER_3', 'PLAYER_4', 'PLAYER_5']] = lineups['GROUP_NAME'].str.split(' - ', expand=True)

# reformat
final_columns = ['PLAYER_1', 'PLAYER_2', 'PLAYER_3', 'PLAYER_4', 'PLAYER_5', 'GP', 'MIN', 'PLUS_MINUS']
lineups = lineups[final_columns]

# only include valid lineups with time minimum
lineups = lineups[lineups['MIN'] >= 18]
#lineups = lineups[lineups['GP'] >= 10]

# create maps
plus_minus_map = access('PLUS_MINUS')
mins_map = access('MIN')

# creates new columns to find each player's plus-minus without the other player
lineups['PLAYER_1_PLUS_MINUS'] = lineups['PLAYER_1'].map(plus_minus_map)
lineups['PLAYER_1_MIN'] = lineups['PLAYER_1'].map(mins_map)
lineups['PLAYER_1_SOLO_PLUS_MINUS'] = ((lineups['PLAYER_1_PLUS_MINUS'] * lineups['PLAYER_1_MIN'] - lineups['PLUS_MINUS'] * lineups['MIN']) / (lineups['PLAYER_1_MIN'] - lineups['MIN']))

lineups['PLAYER_2_PLUS_MINUS'] = lineups['PLAYER_2'].map(plus_minus_map)
lineups['PLAYER_2_MIN'] = lineups['PLAYER_2'].map(mins_map)
lineups['PLAYER_2_SOLO_PLUS_MINUS'] = ((lineups['PLAYER_2_PLUS_MINUS'] * lineups['PLAYER_2_MIN'] - lineups['PLUS_MINUS'] * lineups['MIN']) / (lineups['PLAYER_2_MIN'] - lineups['MIN']))
###
lineups['PLAYER_3_PLUS_MINUS'] = lineups['PLAYER_3'].map(plus_minus_map)
lineups['PLAYER_3_MIN'] = lineups['PLAYER_3'].map(mins_map)
lineups['PLAYER_3_SOLO_PLUS_MINUS'] = ((lineups['PLAYER_3_PLUS_MINUS'] * lineups['PLAYER_3_MIN'] - lineups['PLUS_MINUS'] * lineups['MIN']) / (lineups['PLAYER_3_MIN'] - lineups['MIN']))

lineups['PLAYER_4_PLUS_MINUS'] = lineups['PLAYER_4'].map(plus_minus_map)
lineups['PLAYER_4_MIN'] = lineups['PLAYER_4'].map(mins_map)
lineups['PLAYER_4_SOLO_PLUS_MINUS'] = ((lineups['PLAYER_4_PLUS_MINUS'] * lineups['PLAYER_4_MIN'] - lineups['PLUS_MINUS'] * lineups['MIN']) / (lineups['PLAYER_4_MIN'] - lineups['MIN']))

lineups['PLAYER_5_PLUS_MINUS'] = lineups['PLAYER_5'].map(plus_minus_map)
lineups['PLAYER_5_MIN'] = lineups['PLAYER_5'].map(mins_map)
lineups['PLAYER_5_SOLO_PLUS_MINUS'] = ((lineups['PLAYER_5_PLUS_MINUS'] * lineups['PLAYER_5_MIN'] - lineups['PLUS_MINUS'] * lineups['MIN']) / (lineups['PLAYER_5_MIN'] - lineups['MIN']))
###

# find change of duo plus-minus from normal plus-minus
lineups['PLAYER_1_CHANGE'] = lineups['PLUS_MINUS'] - lineups['PLAYER_1_SOLO_PLUS_MINUS']
lineups['PLAYER_2_CHANGE'] = lineups['PLUS_MINUS'] - lineups['PLAYER_2_SOLO_PLUS_MINUS']
###
lineups['PLAYER_3_CHANGE'] = lineups['PLUS_MINUS'] - lineups['PLAYER_3_SOLO_PLUS_MINUS']
lineups['PLAYER_4_CHANGE'] = lineups['PLUS_MINUS'] - lineups['PLAYER_4_SOLO_PLUS_MINUS']
lineups['PLAYER_5_CHANGE'] = lineups['PLUS_MINUS'] - lineups['PLAYER_5_SOLO_PLUS_MINUS']
###

# find average change
#lineups['AVERAGE_CHANGE'] = (lineups['PLAYER_1_CHANGE'] + lineups['PLAYER_2_CHANGE']) / 2
lineups['AVERAGE_CHANGE'] = (lineups['PLAYER_1_CHANGE'] + lineups['PLAYER_2_CHANGE'] + lineups['PLAYER_3_CHANGE'] + lineups['PLAYER_4_CHANGE'] + lineups['PLAYER_5_CHANGE']) / 5

# calculate z-statistic
lineups['Z_STATISTIC'] = (lineups['AVERAGE_CHANGE'] - lineups['AVERAGE_CHANGE'].mean()) / lineups['AVERAGE_CHANGE'].std(ddof=1)#stats.zscore(lineups['AVERAGE_CHANGE'])

lineups.dropna(inplace=True) # cleans data // need to fix anyway

#print(lineups[['PLAYER_1', 'PLAYER_2', 'MIN', 'AVERAGE_CHANGE']])

# print out what category each duo falls under based on z-statistic
for i in ["Much Worse", "Worse", "Slightly Worse", "Slightly Better", "Better", "Much Better"]:
    print(i)
    if i == "Much Worse":
        print(lineups[lineups['Z_STATISTIC'] < -1.5][['PLAYER_1', 'PLAYER_2', 'PLAYER_3', 'PLAYER_4', 'PLAYER_5', 'Z_STATISTIC']])
    elif i == "Worse":
        print(lineups[(lineups['Z_STATISTIC'] >= -1.5) & (lineups['Z_STATISTIC'] < -1)][['PLAYER_1', 'PLAYER_2', 'PLAYER_3', 'PLAYER_4', 'PLAYER_5', 'Z_STATISTIC']])
    elif i == "Slightly Worse":
        print(lineups[(lineups['Z_STATISTIC'] >= -1) & (lineups['Z_STATISTIC'] < -0.5)][['PLAYER_1', 'PLAYER_2', 'PLAYER_3', 'PLAYER_4', 'PLAYER_5', 'Z_STATISTIC']])
    elif i == "Slightly Better":
        print(lineups[(lineups['Z_STATISTIC'] > 0.5) & (lineups['Z_STATISTIC'] <= 1)][['PLAYER_1', 'PLAYER_2', 'PLAYER_3', 'PLAYER_4', 'PLAYER_5', 'Z_STATISTIC']])
    elif i == "Better":
        print(lineups[(lineups['Z_STATISTIC'] > 1) & (lineups['Z_STATISTIC'] <= 1.5)][['PLAYER_1', 'PLAYER_2', 'PLAYER_3', 'PLAYER_4', 'PLAYER_5', 'Z_STATISTIC']])
    elif i == "Much Better":
        print(lineups[lineups['Z_STATISTIC'] > 1.5][['PLAYER_1', 'PLAYER_2', 'PLAYER_3', 'PLAYER_4', 'PLAYER_5', 'Z_STATISTIC']])
    print("\n\n")


"""
data = lineups['AVERAGE_CHANGE'].dropna()

# Calculate mean and standard deviation
mean = data.mean()
std = data.std(ddof=1)

# Plot histogram of the data, normalized
plt.hist(data, bins=30, density=True, alpha=0.6, color='g', label='Data histogram')

# Generate normal distribution curve
xmin, xmax = plt.xlim()
x = np.linspace(xmin, xmax, 100)
p = norm.pdf(x, mean, std)

# Plot the normal distribution curve
plt.plot(x, p, 'k', linewidth=2, label='Normal distribution')

plt.title('Histogram and Normal Distribution Curve of Average Change')
plt.xlabel('Average Change')
plt.ylabel('Density')
plt.legend()
plt.show()
"""

# Select the column from your DataFrame
data_to_plot = lineups['AVERAGE_CHANGE'].dropna()

# Create the normal probability plot
fig, ax = plt.subplots(figsize=(8, 6))
stats.probplot(data_to_plot, dist="norm", plot=ax)
ax.set_title("Normal Probability Plot")
ax.set_xlabel("Theoretical Quantiles")
ax.set_ylabel("Ordered Values")
plt.grid(True)
plt.show()

