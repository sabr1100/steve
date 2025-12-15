import React, { useEffect, useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import axios from 'axios';
import { ShoppingCart, Minus, Plus } from 'lucide-react';
import { Button } from '../components/ui/button';
import { useCart } from '../contexts/CartContext';
import { useAuth } from '../contexts/AuthContext';
import { API_URL } from '../lib/utils';
import { toast } from 'sonner';

export const ProductDetail = () => {
  const { id } = useParams();
  const navigate = useNavigate();
  const [product, setProduct] = useState(null);
  const [selectedSize, setSelectedSize] = useState('250ml');
  const [quantity, setQuantity] = useState(1);
  const { addToCart } = useCart();
  const { user } = useAuth();

  useEffect(() => {
    fetchProduct();
  }, [id]);

  useEffect(() => {
    if (product) {
      if (product.price_125ml) {
        setSelectedSize('125ml');
      } else if (product.price_250ml) {
        setSelectedSize('250ml');
      }
    }
  }, [product]);

  const fetchProduct = async () => {
    try {
      const response = await axios.get(`${API_URL}/products/${id}`);
      setProduct(response.data);
    } catch (error) {
      console.error('Failed to fetch product:', error);
      navigate('/shop');
    }
  };

  const handleAddToCart = () => {
    if (!product) return;

    const price = selectedSize === '125ml' ? product.price_125ml : product.price_250ml;

    addToCart({
      product_id: product.id,
      product_name: product.name,
      size: selectedSize,
      price: price,
      quantity: quantity,
      image_url: product.image_url,
    });

    toast.success(`Added ${product.name} to cart!`);
  };

  const getCurrentPrice = () => {
    if (!product) return 0;
    return selectedSize === '125ml' ? product.price_125ml : product.price_250ml;
  };

  if (!product) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-purple-600"></div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-white py-12 px-6 lg:px-12">
      <div className="max-w-6xl mx-auto">
        {/* Product Header Section */}
        <div className="grid lg:grid-cols-2 gap-16 mb-16">
          {/* Product Image */}
          <div className="flex items-center justify-center bg-purple-25 rounded-2xl p-12">
            <img
              src={product.image_url}
              alt={product.name}
              className="w-full max-w-md h-auto object-contain"
            />
          </div>

          {/* Product Info */}
          <div>
            <h1 className="text-5xl font-heading font-light mb-6">{product.name}</h1>
            
            {product.headline && (
              <h2 className="text-2xl font-heading font-light mb-4 text-stone-700">
                {product.headline}
              </h2>
            )}

            {/* Key Benefits */}
            {product.benefits && product.benefits.length > 0 && (
              <div className="mb-8">
                <ul className="space-y-3">
                  {product.benefits.slice(0, 4).map((benefit, index) => (
                    <li key={index} className="flex items-start">
                      <span className="text-purple-600 mr-3 font-bold text-lg">•</span>
                      <span className="text-stone-700">{benefit}</span>
                    </li>
                  ))}
                </ul>
              </div>
            )}

            {/* Size Selection */}
            <div className="mb-6">
              <p className="text-sm font-medium uppercase tracking-wider mb-3">SIZE</p>
              <div className="flex gap-3">
                {product.price_125ml && (
                  <Button
                    variant={selectedSize === '125ml' ? 'default' : 'outline'}
                    className="flex-1 h-12"
                    onClick={() => setSelectedSize('125ml')}
                  >
                    125ML
                  </Button>
                )}
                {product.price_250ml && (
                  <Button
                    variant={selectedSize === '250ml' ? 'default' : 'outline'}
                    className="flex-1 h-12"
                    onClick={() => setSelectedSize('250ml')}
                  >
                    250ML
                  </Button>
                )}
              </div>
            </div>

            {/* Subscription Option */}
            <div className="mb-6">
              <p className="text-sm font-medium uppercase tracking-wider mb-3">SUBSCRIBE</p>
              <div className="h-12 border border-stone-300 rounded flex items-center px-4 text-stone-500">
                Subscribe option
              </div>
            </div>

            {/* Quantity & Add to Cart */}
            <div className="flex gap-4 mb-6">
              <div className="flex items-center border border-stone-300 rounded">
                <Button
                  variant="ghost"
                  size="sm"
                  onClick={() => setQuantity(Math.max(1, quantity - 1))}
                  className="px-3"
                >
                  <Minus className="h-4 w-4" />
                </Button>
                <span className="px-4 font-medium">{quantity}</span>
                <Button
                  variant="ghost"
                  size="sm"
                  onClick={() => setQuantity(quantity + 1)}
                  className="px-3"
                >
                  <Plus className="h-4 w-4" />
                </Button>
              </div>

              <Button
                onClick={handleAddToCart}
                className="flex-1 bg-black hover:bg-stone-800 text-white h-12 text-base font-medium"
              >
                <ShoppingCart className="mr-2 h-5 w-5" />
                ADD TO CART - ${getCurrentPrice()?.toLocaleString()}
              </Button>
            </div>
          </div>
        </div>

        {/* Full Content Sections */}
        <div className="max-w-4xl mx-auto space-y-16">
          {/* Display full content from Word documents */}
          {product.full_content && product.full_content.length > 0 && (
            <div className="prose prose-stone max-w-none">
              {product.full_content.map((paragraph, index) => {
                // Check if it's a heading (all caps or starts with special markers)
                const isHeading = paragraph === paragraph.toUpperCase() && paragraph.length < 100;
                const isSubheading = paragraph.includes('—') || paragraph.includes(':') && paragraph.length < 150;
                
                if (isHeading) {
                  return (
                    <h2 key={index} className="text-3xl font-heading font-light mt-12 mb-6 text-center">
                      {paragraph}
                    </h2>
                  );
                } else if (isSubheading) {
                  return (
                    <h3 key={index} className="text-xl font-medium mt-8 mb-4">
                      {paragraph}
                    </h3>
                  );
                } else {
                  return (
                    <p key={index} className="mb-4 text-stone-700 leading-relaxed">
                      {paragraph}
                    </p>
                  );
                }
              })}
            </div>
          )}

          {/* Reviews Section */}
          <div className="mt-16">
            <h2 className="text-3xl font-heading font-light mb-8 text-center">Reviews</h2>
            <div className="space-y-6">
              {/* Display customer reviews from full_content or a reviews section */}
              <p className="text-stone-600 text-center">Customer reviews will be displayed here</p>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
