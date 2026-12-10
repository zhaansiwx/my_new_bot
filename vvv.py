import random

class Hero:
    def __init__(self, name: str, hp: int, attack: int):
        self.name = name
        self.hp = hp
        self.attack = attack

    def hit(self, target):
        target.hp -= self.attack
        print(f"{self.name} {target.name} ұрды - {target.hp} HP қалды")

    def is_alive(self):
        return self.hp > 0

    def __str__(self):
        return f"{self.name} {self.hp} HP {self.attack}"

class Warrior(Hero):
    def __init__(self, name: str, hp: int = 120, attack: int = 16, armor: int = 4):
        super().__init__(name, hp, attack)
        self.armor = armor

    def hit(self, target):
        dmg = self.attack + random.randint(0, 6)
        target.hp -= dmg
        print(f"⚔️ {self.name} (Warrior) {target.name} семсермен ұрды ({dmg} зақым) - {target.hp} HP қалды")

class Mage(Hero):
    def __init__(self, name: str, hp: int = 85, attack: int = 22, mana: int = 50):
        super().__init__(name, hp, attack)
        self.mana = mana

    def hit(self, target):
        if self.mana >= 15:
            self.mana -= 15
            dmg = self.attack + 10
            target.hp -= dmg
            print(f"🔮 {self.name} (Mage) {target.name} сиқырмен ұрды ({dmg} зақым, {self.mana} Mana) - {target.hp} HP қалды")
        else:
            target.hp -= self.attack
            print(f"✨ {self.name} (Mage) {target.name} қарапайым соққы берді ({self.attack} зақым) - {target.hp} HP қалды")

class Archer(Hero):
    def __init__(self, name: str, hp: int = 100, attack: int = 18, crit_chance: float = 0.35):
        super().__init__(name, hp, attack)
        self.crit_chance = crit_chance

    def hit(self, target):
        is_crit = random.random() < self.crit_chance
        dmg = int(self.attack * 1.5) if is_crit else self.attack
        target.hp -= dmg
        crit_text = " КРИТ!" if is_crit else ""
        print(f"🏹 {self.name} (Archer) {target.name} жебемен атты{crit_text} ({dmg} зақым) - {target.hp} HP қалды")

if __name__ == "__main__":
    warrior = Warrior("Zhans", 120, 16)
    mage = Mage("Zangar", 85, 22)
    archer = Archer("Ernur", 100, 18)

    heroes = [warrior, mage, archer]
    for h in heroes:
        print(h)

    round_num = 1
    while len([h for h in heroes if h.is_alive()]) > 1:
        print(f"--- {round_num}-раунд ---")
        alive = [h for h in heroes if h.is_alive()]
        for attacker in alive:
            if not attacker.is_alive():
                continue
            targets = [h for h in heroes if h is not attacker and h.is_alive()]
            if not targets:
                break
            target = random.choice(targets)
            attacker.hit(target)
        round_num += 1

    winner = next(h for h in heroes if h.is_alive())
    print(f"{winner.name} жеңді! раунд саны: {round_num - 1}")