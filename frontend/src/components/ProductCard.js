import React from 'react';
import { useNavigate } from 'react-router-dom';
import { ShoppingCart, Heart } from 'lucide-react';
import { Button } from './ui/button';
import { Card } from './ui/card';
import { useCart } from '../contexts/CartContext';
import { toast } from 'sonner';

export const ProductCard = ({ product }) => {
  const navigate = useNavigate();
  const { addToCart } = useCart();

  const handleAddToCart = async (e) => {
    e.stopPropagation();
    try {
      await addToCart(product, '125ml', 1);
      toast.success('Added to cart!');
    } catch (error) {
      toast.error('Failed to add to cart');
    }
  };

  return (
    <Card
      className="group cursor-pointer overflow-hidden border-stone-200 hover:border-stone-400 transition-all duration-300 bg-white/50 backdrop-blur-sm"
      onClick={() => navigate(`/product/${product.id}`)}
      data-testid={`product-card-${product.id}`}
    >
      <div className="aspect-square overflow-hidden bg-white flex items-center justify-center p-6">
        <img
          src={product.image_url}
          alt={product.name}
          className="w-full h-full object-contain group-hover:scale-105 transition-transform duration-500"
          data-testid="product-image"
        />
      </div>
      <div className="p-6">
        <h3 className="font-heading text-xl mb-2" data-testid="product-name">
          {product.name}
        </h3>
        <p className="text-sm text-stone-600 mb-4 line-clamp-2" data-testid="product-description">
          {product.description}
        </p>
        
        <div className="flex items-center justify-between mb-4">
          <div>
            <p className="text-xs font-mono uppercase tracking-widest text-stone-500 mb-1">
              From
            </p>
            <p className="text-2xl font-heading" data-testid="product-price">
              ${product.price_125ml}
            </p>
          </div>
          {product.rating > 0 && (
            <div className="text-right">
              <div className="flex items-center" data-testid="product-rating">
                <span className="text-yellow-500 mr-1">★</span>
                <span className="text-sm font-medium">{product.rating}</span>
              </div>
              <p className="text-xs text-stone-500">
                {product.reviews_count} reviews
              </p>
            </div>
          )}
        </div>

        <div className="flex gap-2">
          <Button
            className="flex-1 rounded-full"
            onClick={handleAddToCart}
            data-testid="add-to-cart-button"
          >
            <ShoppingCart className="h-4 w-4 mr-2" />
            Add to Cart
          </Button>
          <Button
            variant="outline"
            size="icon"
            className="rounded-full"
            onClick={(e) => e.stopPropagation()}
            data-testid="wishlist-button"
          >
            <Heart className="h-4 w-4" />
          </Button>
        </div>
      </div>
    </Card>
  );
};