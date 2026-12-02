import json
import random
import string

class Bank:
    database = "data.json"
    data = []

    try:
        with open(database, "r") as fs:
            data = json.loads(fs.read())
    except (FileNotFoundError, json.JSONDecodeError):
        data = []
    except Exception as err:
        print(f"Error occurred while loading data: {err}")

    @classmethod
    def __update(cls):
        with open(cls.database, "w") as fs:
            fs.write(json.dumps(cls.data, indent=4))

    @staticmethod
    def __generate_accountno():
        digit = random.choices(string.digits, k=3)
        alpha = random.choices(string.ascii_letters, k=2)
        special = random.choices("!@#$%^&*()_+", k=2)
        acc_id = digit + alpha + special
        random.shuffle(acc_id)
        return "".join(acc_id)

    def CreateAccount(self):
        info = {
            "name": input("Enter your name: "),
            "age": int(input("Enter your age: ")),
            "contact": int(input("Enter your contact: ")),
            "email": input("Enter your email ID: "),
            "pin": int(input("Enter your Pin: ")),
            "accountNo.": Bank.__generate_accountno(),
            "balance": 0
        }

        if info["age"] < 18 or len(str(info["pin"])) != 4:
            print("Bank account can not be created...")
        else:
            print("Bank account created successfully...")
            for key, value in info.items():
                print(f"{key}: {value}")

            Bank.data.append(info)
            Bank.__update()

    def DepositMoney(self):
        accountNo = input("Enter your account number: ")
        user.append(i)

        for i in Bank.data:
            if i["accountNo."] == accountNo and i["pin"] == pin:
                amount = int(input("Enter the amount to deposit: "))
                if user == False:
                    print("No such user exists...")
                else:
                    if amount >10000 or amount <= 0:
                        print("Sorry too big amount.")
                    else:
                        user[0]["balance"] += amount
                        Bank.__update()
                        print(f"Amount deposited successfully. New balance: ₹{user[0]['balance']}")
    def WithdrawMoney(self):
        accountNo = input("Enter your account number: ")
        pin = int(input("Enter your pin: "))
        for i in Bank.data:
                    if i["accountNo."] == accountNo and i["pin"] == pin:
                        amount = int(input("Enter the amount to deposit: "))
                        if user == False:
                            print("No such user exists...")
                        else:
                            if user[0]["balance"] < amount:
                                print("Insufficient balance.")
                            else:
                                user[0]["balance"] -= amount
                                Bank.__update()
                                print(f"Amount withdrawn successfully. New balance: ₹{user[0]['balance']}")
       
    def ShowDetails(self):
        accountNo = input("Enter your account number: ")
        pin = int(input("Enter your pin: "))
        user = []
        for i in Bank.data:
            if i["accountNo."] == accountNo and i["pin"] == pin:
                user.append(i)
        for key, value in user[0].items():
            print(f"{key} -> {value}")
            
            
    def DeleteUser(self):
        accountNo = input("Enter your account number:")
        pin = int(input("Enter your pin: "))
        for i in Bank.data:
            if i["accountNo."] == accountNo and i["pin"] == pin:
                user.append(i)
                
                if user== False:
                    print("No such user exists...")
                else:
                    check = input("Do you reall want delete your accout? (y/n): ")
                    if check == "N" or "n":
                        print("Bypassed.")
                    else:
                      Bank.data.remove(user[0])
                      Bank.__update()
                      print("User deleted successfully.")
    
    
    def UpdateDetails(self):
        accountno = inpput("Enter your account number: ")
        pin = int(input("Enter your pin: "))
        user = []
        
        for i in Bank.data:
                    if i["accountNo."] == accountNo and i["pin"] == pin:
                        user.append(i)
        
        if user == False:
                    print("No such user exists...")
        else:
            print("you can not update your account number and balance.")
            print("Fill the details you want to update and leave ")
            
            new_info = {
                "name": input("ENter your name: "),
                "pin": (input("Enter your pin: ")),
                
                "age": (input("Enter your age: ")),
                "contact": (input("Enter your contact: ")),
                "email": input("Enter your email ID: "),
                "contact": input("Enter your address: "),
                
            }
            
            if new_info["name"] == "":
                new_info["name"] = user[0]["name"]
                
            if new_info["pin"]=="":
                            new_info["pin"] = user[0]["pin"]
                
            if new_info["age"] == "":
                new_info["age"] = user[0]["age"]
            
            if new_info["contact"]=="":
                new_info["contact"] = user[0]["contact"]
                
            if new_info["email"]=="":
                new_info["email"] = user[0]["email"]
            
            new_info["accountNo."] = user[0]["accountNo."]
            new_info["balance"] = user[0]["balance"]
            
            if type
                
              
print("Press 1 for Creating account")
print("Press 2 for Depositing money")
print("Press 3 for Withdrawing money")
print("press 4 for Showing details")
print("Press 5 for Deleting user")


user = Bank()
choice = int(input("Enter your choice: "))

if choice == 1:
    user.CreateAccount()
elif choice == 2:
    user.DepositMoney()
elif choice == 3:
    user.WithdrawMoney()
elif choice == 4:
    user.ShowDetails()
elif choice == 5:
    user.DeleteUser()
else:
    print("Invalid choice.")