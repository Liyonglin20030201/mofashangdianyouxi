import threading
import time
from datetime import datetime, timedelta
from typing import Optional, Callable
from .data_storage import DataStorage, GameEventType, UserData


class StaminaSystem:
    def __init__(self, data_storage: DataStorage,
                 max_stamina: int = 100,
                 recovery_minutes: int = 5,
                 recovery_amount: int = 1,
                 synthesis_cost: int = 1):
        self.data_storage = data_storage
        self.max_stamina = max_stamina
        self.recovery_minutes = recovery_minutes
        self.recovery_amount = recovery_amount
        self.synthesis_cost = synthesis_cost
        
        self._recovery_thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()
        self._lock = threading.Lock()
    
    def start_recovery_timer(self) -> None:
        if self._recovery_thread is None or not self._recovery_thread.is_alive():
            self._stop_event.clear()
            self._recovery_thread = threading.Thread(target=self._recovery_loop, daemon=True)
            self._recovery_thread.start()
    
    def stop_recovery_timer(self) -> None:
        self._stop_event.set()
        if self._recovery_thread and self._recovery_thread.is_alive():
            self._recovery_thread.join(timeout=2)
    
    def stop(self) -> None:
        self.stop_recovery_timer()
    
    def _recovery_loop(self) -> None:
        while not self._stop_event.is_set():
            time.sleep(60)
            if not self._stop_event.is_set():
                self._check_and_recover_stamina()
    
    def _check_and_recover_stamina(self) -> None:
        user_data = self.data_storage.get_user_data()
        if not user_data:
            return
        
        with self._lock:
            if user_data.stamina >= user_data.max_stamina:
                return
            
            last_recovery_time = self._get_last_recovery_time(user_data)
            now = datetime.now()
            
            minutes_since_last = (now - last_recovery_time).total_seconds() / 60
            
            if minutes_since_last >= self.recovery_minutes:
                recovery_count = int(minutes_since_last // self.recovery_minutes)
                actual_recovery = min(
                    recovery_count * self.recovery_amount,
                    user_data.max_stamina - user_data.stamina
                )
                
                if actual_recovery > 0:
                    new_stamina = user_data.stamina + actual_recovery
                    self.data_storage.update_stamina(new_stamina)
                    self.data_storage.update_stamina_recovery_time(now)
    
    def _get_last_recovery_time(self, user_data: UserData) -> datetime:
        if user_data.last_stamina_recovery_time:
            try:
                return datetime.fromisoformat(user_data.last_stamina_recovery_time)
            except ValueError:
                pass
        return datetime.now()
    
    def calculate_missed_recovery(self) -> int:
        user_data = self.data_storage.get_user_data()
        if not user_data:
            return 0
        
        if user_data.stamina >= user_data.max_stamina:
            return 0
        
        last_recovery_time = self._get_last_recovery_time(user_data)
        now = datetime.now()
        
        minutes_since_last = (now - last_recovery_time).total_seconds() / 60
        recovery_count = int(minutes_since_last // self.recovery_minutes)
        
        max_possible = user_data.max_stamina - user_data.stamina
        actual_recovery = min(recovery_count * self.recovery_amount, max_possible)
        
        return actual_recovery
    
    def apply_missed_recovery(self) -> int:
        missed = self.calculate_missed_recovery()
        if missed > 0:
            user_data = self.data_storage.get_user_data()
            if user_data:
                new_stamina = user_data.stamina + missed
                self.data_storage.update_stamina(new_stamina)
                self.data_storage.update_stamina_recovery_time()
        return missed
    
    def can_synthesize(self) -> bool:
        user_data = self.data_storage.get_user_data()
        if not user_data:
            return False
        return user_data.stamina >= self.synthesis_cost
    
    def consume_stamina_for_synthesis(self) -> bool:
        if not self.can_synthesize():
            return False
        
        user_data = self.data_storage.get_user_data()
        if user_data:
            new_stamina = user_data.stamina - self.synthesis_cost
            self.data_storage.update_stamina(new_stamina)
            
            if new_stamina + self.synthesis_cost == user_data.max_stamina:
                self.data_storage.update_stamina_recovery_time()
            
            return True
        return False
    
    def get_current_stamina(self) -> int:
        user_data = self.data_storage.get_user_data()
        return user_data.stamina if user_data else 0
    
    def get_max_stamina(self) -> int:
        user_data = self.data_storage.get_user_data()
        return user_data.max_stamina if user_data else self.max_stamina
    
    def get_stamina_percentage(self) -> float:
        current = self.get_current_stamina()
        max_stamina = self.get_max_stamina()
        if max_stamina == 0:
            return 0.0
        return (current / max_stamina) * 100
    
    def get_next_recovery_time(self) -> Optional[datetime]:
        user_data = self.data_storage.get_user_data()
        if not user_data:
            return None
        
        if user_data.stamina >= user_data.max_stamina:
            return None
        
        last_recovery_time = self._get_last_recovery_time(user_data)
        next_recovery = last_recovery_time + timedelta(minutes=self.recovery_minutes)
        now = datetime.now()
        
        if next_recovery < now:
            minutes_past = (now - last_recovery_time).total_seconds() // 60
            intervals = minutes_past // self.recovery_minutes + 1
            next_recovery = last_recovery_time + timedelta(minutes=intervals * self.recovery_minutes)
        
        return next_recovery
    
    def get_time_until_next_recovery(self) -> Optional[timedelta]:
        next_recovery = self.get_next_recovery_time()
        if next_recovery is None:
            return None
        
        now = datetime.now()
        if next_recovery <= now:
            return timedelta(seconds=0)
        
        return next_recovery - now
    
    def add_stamina(self, amount: int) -> int:
        user_data = self.data_storage.get_user_data()
        if user_data and amount > 0:
            new_stamina = min(user_data.stamina + amount, user_data.max_stamina)
            self.data_storage.update_stamina(new_stamina)
            return new_stamina
        return user_data.stamina if user_data else 0
    
    def set_max_stamina(self, new_max: int) -> None:
        user_data = self.data_storage.get_user_data()
        if user_data:
            user_data.max_stamina = max(1, new_max)
            if user_data.stamina > user_data.max_stamina:
                user_data.stamina = user_data.max_stamina
                self.data_storage.update_stamina(user_data.stamina)
