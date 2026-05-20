total_exp = 0
level = 1
xp_per_level = 10
count = 1
while count < 200:
    print("current_level: ",level)
    level = total_exp // xp_per_level + 1
    print(level)
    total_exp += 5
    count += 1


 # Base scaling factor for level calculation
        
        
        # Adjust the scaling factor based on the current level

