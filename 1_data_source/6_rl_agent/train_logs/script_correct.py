f = open("complete_man2.txt", "r")
content = f.read()
f.close()
content = content.split("\n")

fW = open("complete_man2_v2.txt", "w+")
for line in content:
    if not line.startswith("\t"):
        parts = line.split("\t")
        parts = [part.strip() for part in parts]
        parts[0] = str(int(parts[0])+441)
        parts[1] = str(int(parts[1])-7)
        line = " \t ".join(parts)
    fW.write(line)
    fW.write("\n")
fW.close()




f = open("complete_man1.txt", "r")
content = f.read()
f.close()
content = content.split("\n")

last_best = 0
fW = open("complete_man1_v2.txt", "w+")
for line in content:
    printL = False
    if not line.startswith("\t"):
        print(line)
        parts = line.split("\t")
        if int(parts[0]) < 440:
            reward = float(parts[3])
            if reward > last_best:
                last_best = reward
                printL = True
    fW.write(line)
    fW.write("\n")
    if printL:
        fW.write("\t saved last best checkpoint...")
        fW.write("\n")
fW.close()