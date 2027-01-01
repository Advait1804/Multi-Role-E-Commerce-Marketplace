import React, { createContext, useCallback, useEffect, useRef, useState } from 'react';
import { useAuth } from '../hooks/useAuth';
import { cartService } from '../services/cartService';

export const CartContext = createContext(null);

export const useCart = () => {
  const context = React.useContext(CartContext);
  if (!context) {
    throw new Error('useCart must be used within a CartProvider');
  }
  return context;
};

export const formatPaise = (paise) => {
  if (typeof paise !== 'number' || isNaN(paise)) return '₹0.00';
  const rupees = paise / 100.0;
  return `₹${rupees.toLocaleString('en-IN', {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  })}`;
};

export const CartProvider = ({ children }) => {
  const { isAuthenticated, user } = useAuth();
  const [items, setItems] = useState([]);
  const [totalAmountPaise, setTotalAmountPaise] = useState(0);
  const [totalItemCount, setTotalItemCount] = useState(0);
  const [isLoading, setIsLoading] = useState(false);
  const [isSyncing, setIsSyncing] = useState(false);
  const [errorMessage, setErrorMessage] = useState(null);

  const debounceTimers = useRef({});

  // Helper to load and save last seen prices map in localStorage
  const getLastSeenPrices = () => {
    try {
      return JSON.parse(localStorage.getItem('cart_last_seen_prices') || '{}');
    } catch {
      return {};
    }
  };

  const saveLastSeenPrices = (pricesMap) => {
    localStorage.setItem('cart_last_seen_prices', JSON.stringify(pricesMap));
  };

  const fetchCart = useCallback(async () => {
    if (!isAuthenticated || user?.role !== 'customer') {
      setItems([]);
      setTotalAmountPaise(0);
      setTotalItemCount(0);
      return;
    }

    try {
      setIsLoading(true);
      const res = await cartService.getCart();
      if (res.success && res.data) {
        const lastSeen = getLastSeenPrices();
        const updatedLastSeen = { ...lastSeen };

        const enrichedItems = (res.data.items || []).map((item) => {
          const oldSeen = lastSeen[item.product_id];
          const hasPriceChanged = oldSeen !== undefined && oldSeen !== item.unit_price_paise;
          // Store latest seen price
          updatedLastSeen[item.product_id] = item.unit_price_paise;

          return {
            ...item,
            hasPriceChanged,
            old_price_paise: oldSeen,
          };
        });

        saveLastSeenPrices(updatedLastSeen);
        setItems(enrichedItems);
        setTotalAmountPaise(res.data.total_amount_paise || 0);
        setTotalItemCount(res.data.total_item_count || 0);
      }
    } catch (err) {
      setErrorMessage(err.response?.data?.error?.message || 'Failed to fetch cart');
    } finally {
      setIsLoading(false);
    }
  }, [isAuthenticated, user?.role]);

  useEffect(() => {
    fetchCart();
  }, [fetchCart]);

  // Instant optimistic update with debounced server call
  const updateQuantity = useCallback(
    (productId, newQuantity) => {
      if (newQuantity < 1) return;

      // 1. Immediately recompute line total and cart total locally
      setItems((prevItems) => {
        let updated = false;
        const newItems = prevItems.map((item) => {
          if (item.product_id === productId) {
            updated = true;
            const lineTotal = item.unit_price_paise * newQuantity;
            return {
              ...item,
              quantity: newQuantity,
              line_total_paise: lineTotal,
            };
          }
          return item;
        });

        if (updated) {
          const newTotal = newItems.reduce((sum, it) => sum + it.line_total_paise, 0);
          const newCount = newItems.reduce((sum, it) => sum + it.quantity, 0);
          setTotalAmountPaise(newTotal);
          setTotalItemCount(newCount);
        }

        return newItems;
      });

      // 2. Debounce call to server to confirm
      if (debounceTimers.current[productId]) {
        clearTimeout(debounceTimers.current[productId]);
      }

      debounceTimers.current[productId] = setTimeout(async () => {
        try {
          setIsSyncing(true);
          const res = await cartService.updateQuantity(productId, newQuantity);
          if (res.success && res.data) {
            const serverItem = res.data;
            // 3. Replace local numbers with server's if they differ
            setItems((prev) =>
              prev.map((it) =>
                it.product_id === productId
                  ? {
                      ...it,
                      quantity: serverItem.quantity,
                      unit_price_paise: serverItem.unit_price_paise,
                      line_total_paise: serverItem.line_total_paise,
                    }
                  : it
              )
            );
          }
        } catch (err) {
          // In case of error (e.g. stock exceeded), reload full cart from server
          fetchCart();
        } finally {
          setIsSyncing(false);
        }
      }, 350);
    },
    [fetchCart]
  );

  const addItem = async (productId, quantity = 1) => {
    setIsLoading(true);
    try {
      const res = await cartService.addItem(productId, quantity);
      if (res.success) {
        // Record this price as last seen
        if (res.data?.unit_price_paise) {
          const lastSeen = getLastSeenPrices();
          lastSeen[productId] = res.data.unit_price_paise;
          saveLastSeenPrices(lastSeen);
        }
        await fetchCart();
      }
      return res;
    } finally {
      setIsLoading(false);
    }
  };

  const removeItem = async (productId) => {
    setIsLoading(true);
    try {
      await cartService.removeItem(productId);
      const lastSeen = getLastSeenPrices();
      delete lastSeen[productId];
      saveLastSeenPrices(lastSeen);
      await fetchCart();
    } finally {
      setIsLoading(false);
    }
  };

  const clearCart = async () => {
    setIsLoading(true);
    try {
      await cartService.clearCart();
      localStorage.removeItem('cart_last_seen_prices');
      setItems([]);
      setTotalAmountPaise(0);
      setTotalItemCount(0);
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <CartContext.Provider
      value={{
        cart: {
          items,
          total_paise: totalAmountPaise,
        },
        items,
        totalAmountPaise,
        totalItemCount,
        isLoading,
        isSyncing,
        errorMessage,
        addItem,
        updateQuantity,
        removeItem,
        clearCart,
        refreshCart: fetchCart,
      }}
    >
      {children}
    </CartContext.Provider>
  );
};
