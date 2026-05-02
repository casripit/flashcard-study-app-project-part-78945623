#!/usr/bin/env python3
"""
Flashcard Study App
Create decks, add cards (front/back), and study them in the terminal
with a spaced repetition-like loop. Progress saved between sessions in JSON.
"""

import json
import random
import os
from datetime import datetime, timedelta
from typing import Dict, List, Optional

DATA_FILE = "flashcards.json"

class Flashcard:
    def __init__(self, front: str, back: str, deck: str):
        self.front = front
        self.back = back
        self.deck = deck
        self.created = datetime.now().isoformat()
        self.last_reviewed = None
        self.review_count = 0
        self.correct_count = 0
        self.ease_factor = 2.5  # SM-2 algorithm
        self.interval = 1  # days until next review
        self.next_review = datetime.now().isoformat()
    
    def to_dict(self) -> Dict:
        return {
            'front': self.front,
            'back': self.back,
            'deck': self.deck,
            'created': self.created,
            'last_reviewed': self.last_reviewed,
            'review_count': self.review_count,
            'correct_count': self.correct_count,
            'ease_factor': self.ease_factor,
            'interval': self.interval,
            'next_review': self.next_review
        }
    
    @classmethod
    def from_dict(cls, data: Dict) -> 'Flashcard':
        card = cls(data['front'], data['back'], data['deck'])
        card.created = data['created']
        card.last_reviewed = data.get('last_reviewed')
        card.review_count = data.get('review_count', 0)
        card.correct_count = data.get('correct_count', 0)
        card.ease_factor = data.get('ease_factor', 2.5)
        card.interval = data.get('interval', 1)
        card.next_review = data.get('next_review', datetime.now().isoformat())
        return card
    
    def update_review(self, quality: int) -> None:
        """Update card based on review quality (0-5)."""
        self.last_reviewed = datetime.now().isoformat()
        self.review_count += 1
        
        if quality >= 3:
            self.correct_count += 1
        
        # SM-2 algorithm
        self.ease_factor = max(1.3, self.ease_factor + (0.1 - (5 - quality) * (0.08 + (5 - quality) * 0.02)))
        
        if quality < 3:
            self.interval = 1
        elif self.review_count == 1:
            self.interval = 1
        elif self.review_count == 2:
            self.interval = 6
        else:
            self.interval = int(self.interval * self.ease_factor)
        
        next_review_date = datetime.now() + timedelta(days=self.interval)
        self.next_review = next_review_date.isoformat()
    
    def is_due(self) -> bool:
        """Check if card is due for review."""
        return datetime.now() >= datetime.fromisoformat(self.next_review)

class FlashcardApp:
    def __init__(self):
        self.decks = {}
        self.load_data()
    
    def load_data(self) -> None:
        """Load flashcards from JSON file."""
        if not os.path.exists(DATA_FILE):
            return
        
        try:
            with open(DATA_FILE, 'r') as f:
                data = json.load(f)
            
            for deck_name, cards_data in data.items():
                deck_cards = []
                for card_data in cards_data:
                    deck_cards.append(Flashcard.from_dict(card_data))
                self.decks[deck_name] = deck_cards
        except (json.JSONDecodeError, KeyError):
            print("Error loading flashcard data!")
    
    def save_data(self) -> None:
        """Save flashcards to JSON file."""
        data = {}
        for deck_name, cards in self.decks.items():
            data[deck_name] = [card.to_dict() for card in cards]
        
        with open(DATA_FILE, 'w') as f:
            json.dump(data, f, indent=2)
    
    def create_deck(self, deck_name: str) -> bool:
        """Create a new deck."""
        if deck_name in self.decks:
            print(f"Deck '{deck_name}' already exists!")
            return False
        
        self.decks[deck_name] = []
        self.save_data()
        print(f"Created deck: {deck_name}")
        return True
    
    def add_card(self, deck_name: str, front: str, back: str) -> bool:
        """Add a card to a deck."""
        if deck_name not in self.decks:
            print(f"Deck '{deck_name}' does not exist!")
            return False
        
        if not front.strip() or not back.strip():
            print("Both front and back must have content!")
            return False
        
        card = Flashcard(front.strip(), back.strip(), deck_name)
        self.decks[deck_name].append(card)
        self.save_data()
        print(f"Added card to deck '{deck_name}'")
        return True
    
    def list_decks(self) -> None:
        """List all decks with card counts."""
        if not self.decks:
            print("No decks created yet.")
            return
        
        print("\nDecks:")
        print("-" * 30)
        for deck_name, cards in self.decks.items():
            due_count = sum(1 for card in cards if card.is_due())
            total_count = len(cards)
            print(f"{deck_name}: {total_count} cards ({due_count} due)")
    
    def study_deck(self, deck_name: str) -> None:
        """Study cards from a deck using spaced repetition."""
        if deck_name not in self.decks:
            print(f"Deck '{deck_name}' does not exist!")
            return
        
        cards = self.decks[deck_name]
        due_cards = [card for card in cards if card.is_due()]
        
        if not due_cards:
            print(f"No cards due for review in deck '{deck_name}'!")
            return
        
        print(f"\nStudying deck: {deck_name}")
        print(f"Cards due: {len(due_cards)}")
        print("-" * 40)
        print("Rate your recall:")
        print("0 - Total blackout")
        print("1 - Incorrect but remembered something")
        print("2 - Incorrect but easy to recall")
        print("3 - Correct with hesitation")
        print("4 - Correct with some effort")
        print("5 - Perfect recall")
        print("-" * 40)
        
        random.shuffle(due_cards)
        
        for i, card in enumerate(due_cards, 1):
            print(f"\nCard {i}/{len(due_cards)}")
            print(f"Front: {card.front}")
            input("\nPress Enter to see back...")
            print(f"Back: {card.back}")
            
            while True:
                try:
                    quality = int(input("Rate your recall (0-5): "))
                    if 0 <= quality <= 5:
                        break
                    else:
                        print("Please enter a number between 0 and 5.")
                except ValueError:
                    print("Please enter a valid number.")
            
            card.update_review(quality)
            
            if quality >= 3:
                print("Good job!")
            else:
                print("Keep practicing!")
        
        self.save_data()
        print(f"\nSession complete! Reviewed {len(due_cards)} cards.")
    
    def study_all_due(self) -> None:
        """Study all due cards from all decks."""
        all_due_cards = []
        
        for deck_name, cards in self.decks.items():
            due_cards = [card for card in cards if card.is_due()]
            all_due_cards.extend([(deck_name, card) for card in due_cards])
        
        if not all_due_cards:
            print("No cards due for review!")
            return
        
        print(f"\nStudying all due cards")
        print(f"Total cards due: {len(all_due_cards)}")
        print("-" * 40)
        
        random.shuffle(all_due_cards)
        
        for i, (deck_name, card) in enumerate(all_due_cards, 1):
            print(f"\nCard {i}/{len(all_due_cards)} (Deck: {deck_name})")
            print(f"Front: {card.front}")
            input("\nPress Enter to see back...")
            print(f"Back: {card.back}")
            
            while True:
                try:
                    quality = int(input("Rate your recall (0-5): "))
                    if 0 <= quality <= 5:
                        break
                    else:
                        print("Please enter a number between 0 and 5.")
                except ValueError:
                    print("Please enter a valid number.")
            
            card.update_review(quality)
            
            if quality >= 3:
                print("Good job!")
            else:
                print("Keep practicing!")
        
        self.save_data()
        print(f"\nSession complete! Reviewed {len(all_due_cards)} cards.")
    
    def view_deck_stats(self, deck_name: str) -> None:
        """View statistics for a deck."""
        if deck_name not in self.decks:
            print(f"Deck '{deck_name}' does not exist!")
            return
        
        cards = self.decks[deck_name]
        if not cards:
            print(f"No cards in deck '{deck_name}'!")
            return
        
        total_cards = len(cards)
        due_cards = sum(1 for card in cards if card.is_due())
        total_reviews = sum(card.review_count for card in cards)
        total_correct = sum(card.correct_count for card in cards)
        avg_accuracy = (total_correct / total_reviews * 100) if total_reviews > 0 else 0
        
        print(f"\nStatistics for deck: {deck_name}")
        print("-" * 40)
        print(f"Total cards: {total_cards}")
        print(f"Cards due: {due_cards}")
        print(f"Total reviews: {total_reviews}")
        print(f"Correct answers: {total_correct}")
        print(f"Accuracy: {avg_accuracy:.1f}%")
        
        # Show cards by difficulty
        easy_cards = sum(1 for card in cards if card.interval >= 21)
        medium_cards = sum(1 for card in cards if 7 <= card.interval < 21)
        hard_cards = sum(1 for card in cards if card.interval < 7)
        
        print(f"\nCard difficulty:")
        print(f"Easy (21+ days): {easy_cards}")
        print(f"Medium (7-20 days): {medium_cards}")
        print(f"Hard (0-6 days): {hard_cards}")
    
    def delete_deck(self, deck_name: str) -> bool:
        """Delete a deck and all its cards."""
        if deck_name not in self.decks:
            print(f"Deck '{deck_name}' does not exist!")
            return False
        
        confirm = input(f"Delete deck '{deck_name}' and all its cards? (yes/no): ").strip().lower()
        if confirm == 'yes':
            del self.decks[deck_name]
            self.save_data()
            print(f"Deleted deck: {deck_name}")
            return True
        else:
            print("Deletion cancelled.")
            return False
    
    def main_menu(self) -> None:
        """Main application menu."""
        while True:
            print("\n" + "=" * 40)
            print("FLASHCARD STUDY APP")
            print("=" * 40)
            print("1. Create Deck")
            print("2. Add Card")
            print("3. List Decks")
            print("4. Study Deck")
            print("5. Study All Due")
            print("6. Deck Statistics")
            print("7. Delete Deck")
            print("8. Exit")
            
            choice = input("\nSelect option (1-8): ").strip()
            
            if choice == '1':
                deck_name = input("Enter deck name: ").strip()
                if deck_name:
                    self.create_deck(deck_name)
            
            elif choice == '2':
                self.list_decks()
                deck_name = input("Enter deck name: ").strip()
                if deck_name and deck_name in self.decks:
                    front = input("Front of card: ").strip()
                    back = input("Back of card: ").strip()
                    self.add_card(deck_name, front, back)
            
            elif choice == '3':
                self.list_decks()
            
            elif choice == '4':
                self.list_decks()
                deck_name = input("Enter deck name: ").strip()
                if deck_name:
                    self.study_deck(deck_name)
            
            elif choice == '5':
                self.study_all_due()
            
            elif choice == '6':
                self.list_decks()
                deck_name = input("Enter deck name: ").strip()
                if deck_name:
                    self.view_deck_stats(deck_name)
            
            elif choice == '7':
                self.list_decks()
                deck_name = input("Enter deck name to delete: ").strip()
                if deck_name:
                    self.delete_deck(deck_name)
            
            elif choice == '8':
                print("Goodbye!")
                break
            
            else:
                print("Invalid choice! Please try again.")

def main():
    """Main function."""
    app = FlashcardApp()
    app.main_menu()

if __name__ == "__main__":
    main()
