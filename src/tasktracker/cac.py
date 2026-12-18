# import datetime, time, os, readchar, json

# x = datetime.datetime.now()

# # print("Month:",{x.strftime("%B")})
# # print("Day:",{x.strftime("%d")})
# # print("Year:",{x.strftime("%Y")})

# homework = []


# # ⬜⬜⬜
# # ⬜06⬜
# # ⬜⬜⬜
# def make_list():
#     x = 1
#     calender = []
#     for i in range(15):
#         row = []
#         for j in range(21):
#             if j == 1 or j == 4 or j == 7 or j == 10 or j == 13 or j == 16 or j == 19:
#                 if (
#                     i == 1
#                     or i == 4
#                     or i == 7
#                     or i == 10
#                     or i == 13
#                     or i == 16
#                     or i == 19
#                     or i == 22
#                 ):
#                     if len(str(x)) == 1:
#                         row.append(f"{x:02d}")
#                     else:
#                         row.append(str(x))
#                     x = x + 1
#                 else:
#                     row.append("⬜")
#             else:
#                 row.append("⬜")
#         calender.append(row)
#     for i in range(10):
#         print("".join(calender[i]))


# def load_hw():
#     filename = "homework.json"
#     if os.path.exists(filename):
#         with open(filename, "r") as f:
#             return json.load(f)
#     else:
#         return []


# while True:
#     homework = load_hw()
#     print(r"""
#                        _       
#  _____       _   _    | |      
# |_   _|___ _| |_| |_ _|_|___   
#   | | | -_| . | . | | | |_ -|  
#   |_| |___|___|___|_  | |___|  
#                   |___|                                     
#  _____             _ ___ _     
# |_   _|___ ___ ___|_|  _|_|___ 
#   | | | -_|  _|  _| |  _| |  _|
#   |_| |___|_| |_| |_|_| |_|___|

#  _____         _               
# |_   _|___ ___| |___           
#   | | | . | . | |_ -|          
#   |_| |___|___|_|___|          
#                                """)
#     choice = int(
#         input(
#             "\n1) add an assignment\n2) Want to change an assignment's status\n3) see a to do list\nor\n4) view your calender\n"
#         )
#     )

#     if choice == 1:
#         os.system("clear")

#         name = input("What is the assignment's name ::")
#         due_date = int(input("How many days is this due in :: "))
#         subject = input("What subject is it :: ")
#         points = int(input("How many points is the assignment worth :: "))
#         complete = False
#         details = {
#             "name": name,
#             "due date": due_date,
#             "subject": subject,
#             "points": points,
#             "completed?": complete,
#         }
#         homework.append(details)
#         y = f"{name}:\ndue in {due_date} days\nsubject is {subject}\nworth {points} points\ncompletion is {complete}\n\n\n\n"
#         filename = "homework.json"
#         # mode='a' if append else 'w'
#         with open(filename, "w") as f:
#             json.dump(homework, f, indent=2)

#     elif choice == 2:
#         os.system("clear")
#         changed_assignment = input(
#             f"{homework}\nWhich assignment do you want to change :: "
#         )
#         for i in homework:
#             if i.get("name")==changed_assignment:
#                 i["completed?"]=True
#         filename = "homework.json"
#         with open(filename, "w") as f:
#             json.dump(homework, f, indent=2)
#         # if changed_assignment in homework:
#         #     homework[changed_assignment][3] = True

#     elif choice == 3:
#         # filename='homework.json'
#         # with open(filename,'r') as f:
#         #   print(f.read(), end="")
#         for i in range(len(homework)):
#             task = homework[i]
#             print(task["name"])
#             print(task["due date"])
#             print(task["subject"])
#             print(task["points"])
#             print(task["completed?"])

#     elif choice == 4:
#         make_list()
#     else:
#         print("The character(s) that you have typed are invalid. Please try again.")
#     # if choice != 3:
#     #   os.system("clear")
#     # homework[name]=due_date
#     print(homework)

import datetime
import os
import json

def load_homework(filename="homework.json"):
    if os.path.exists(filename):
        try:
            with open(filename, "r") as f:
                return json.load(f)
        except json.JSONDecodeError:
            return []
    return []

def save_homework(homework, filename="homework.json"):
    with open(filename, "w") as f:
        json.dump(homework, f, indent=2)

def add_task(homework, name, due_date, subject, points, completed=False):
    details = {
        "name": name,
        "due date": int(due_date),
        "subject": subject,
        "points": int(points),
        "completed?": bool(completed)
    }
    homework.append(details)
    return homework

def update_task(homework, index, name, due_date, subject, points, completed):
    if 0 <= index < len(homework):
        homework[index] = {
            "name": name,
            "due date": int(due_date),
            "subject": subject,
            "points": int(points),
            "completed?": bool(completed)
        }
    return homework

def delete_task(homework, index):
    if 0 <= index < len(homework):
        homework.pop(index)
    return homework

def clear_completed_tasks(homework):
    return [task for task in homework if not task.get("completed?", False)]

def make_list():
    x = 1
    calender = []
    for i in range(15):
        row = []
        for j in range(21):
            if j in [1, 4, 7, 10, 13, 16, 19]:
                if i in [1, 4, 7, 10, 13, 16, 19, 22]:
                    if len(str(x)) == 1:
                        row.append(f"{x:02d}")
                    else:
                        row.append(str(x))
                    x += 1
                else:
                    row.append("⬜")
            else:
                row.append("⬜")
        calender.append(row)
    for i in range(10):
        print("".join(calender[i]))

if __name__ == "__main__":
    while True:
        homework = load_homework()
        print(r"""
                    _       
_____        _   _   | |      
|_   _|___ _| |_| |_ _|_|___   
  | | | -_| . | . | | | |_ -|  
  |_| |___|___|___|_  | |___|  
                  |___|        
_____              _ ___ _     
|_  _|___ ___ ___|_| _|_|___ 
  | | | -_|  _|  _| | _| |  _|
  |_| |___|_| |_| |_|_| |_|___|
_____          _               
|_  _|___ ___| |___           
  | | | . | . | |_ -|          
  |_| |___|___|___|          
""")
        try:
            choice = int(
                input(
                    "\n1) add an assignment\n2) to change an assignment's status\n3) see a to do list\nor\n4) view your calender\n"
                )
            )
        except ValueError:
            print("Please enter a valid number.")
            continue

        if choice == 1:
            os.system("clear" if os.name == "posix" else "cls")
            name = input("What is the assignment's name :: ")
            try:
                due_date = int(input("How many days is this due in :: "))
                points = int(input("How many points is the assignment worth :: "))
            except ValueError:
                print("Invalid integer for due date or points.")
                continue
            subject = input("What subject is it :: ")
            add_task(homework, name, due_date, subject, points, False)
            save_homework(homework)

        elif choice == 2:
            os.system("clear" if os.name == "posix" else "cls")
            changed_assignment = input(f"{homework}\nWhich assignment do you want to change :: ")
            found = False
            for i in homework:
                if i.get("name") == changed_assignment:
                    i["completed?"] = True
                    found = True
            if found:
                save_homework(homework)
            else:
                print("Assignment not found")

        elif choice == 3:
            for task in homework:
                print(task["name"])
                print(task["due date"])
                print(task["subject"])
                print(task["points"])
                print(task["completed?"])

        elif choice == 4:
            make_list()
        else:
            print("The character(s) that you have typed are invalid.")