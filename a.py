import random
import string



def generate_accountno():
    digit = random.choice(string.digits,k=3)
    alpha = random.choice(string.ascii_letters,k=2)
    special = random.choice("!@#$%^&*()_+",k=2)
    id = digit + alpha + special
    random.shuffle(id)
    return "".join(id)



for i in data:
    if i["accountNo."] == accountNo and i["pin"] == pin:
        print(i)
       
       
       
user =[]

for i in data:
    if i["accountNo."] == accountNo and i["pin"] == pin:
        user.append(i)
        print(user)

