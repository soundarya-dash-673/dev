import threading
import time
from typing import Any, Optional, Dict

class Node:
    """Helper class for the Doubly Linked List."""
    def __init__(self, key: Any, value: Any, expiry: float):
        self.key = key
        self.value = value
        self.expiry = expiry
        self.prev: Optional['Node'] = None
        self.next: Optional['Node'] = None

class LRUTTLCache:
    def __init__(self, capacity: int, default_ttl: int = 300):
        if capacity <= 0:
            raise ValueError("Capacity must be positive")
            
        self.capacity = capacity
        self.default_ttl = default_ttl
        self.cache: Dict[Any, Node] = {}
        self.lock = threading.RLock()  # Reentrant lock for thread safety
        
        # Sentinel nodes to simplify boundary logic
        self.head = Node(None, None, 0)
        self.tail = Node(None, None, 0)
        self.head.next = self.tail
        self.tail.prev = self.head

    def _remove(self, node: Node):
        """Removes a node from the linked list."""
        node.prev.next = node.next
        node.next.prev = node.prev

    def _add_to_front(self, node: Node):
        """Adds a node immediately after the head (most recent)."""
        node.next = self.head.next
        node.prev = self.head
        self.head.next.prev = node
        self.head.next = node

    def get(self, key: Any) -> Optional[Any]:
        with self.lock:
            if key not in self.cache:
                return None
            
            node = self.cache[key]
            
            # Check for expiration
            if time.time() > node.expiry:
                self._delete_node(key)
                return None
            
            # Move to front (Update LRU status)
            self._remove(node)
            self._add_to_front(node)
            return node.value

    def put(self, key: Any, value: Any, ttl: Optional[int] = None):
        if key is None:
            raise ValueError("Key cannot be None")

        expiry = time.time() + (ttl if ttl is not None else self.default_ttl)
        
        with self.lock:
            if key in self.cache:
                self._delete_node(key)
            
            if len(self.cache) >= self.capacity:
                # Evict the least recently used (at the tail)
                self._delete_node(self.tail.prev.key)
                
            new_node = Node(key, value, expiry)
            self.cache[key] = new_node
            self._add_to_front(new_node)

    def _delete_node(self, key: Any):
        """Internal helper to clean up map and list."""
        if key in self.cache:
            node = self.cache.pop(key)
            self._remove(node)

    def __len__(self):
        with self.lock:
            return len(self.cache)