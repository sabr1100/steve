import React, { useEffect, useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import axios from 'axios';
import { ShoppingCart, Heart, Star } from 'lucide-react';
import { Button } from '../components/ui/button';
import { Card } from '../components/ui/card';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '../components/ui/tabs';
import { useCart } from '../contexts/CartContext';
import { useAuth } from '../contexts/AuthContext';
import { API_URL, getAuthHeaders } from '../lib/utils';
import { toast } from 'sonner';

export const ProductDetail = () => {
  const { id } = useParams();
  const navigate = useNavigate();
  const [product, setProduct] = useState(null);
  const [selectedSize, setSelectedSize] = useState('125ml');
  const [quantity, setQuantity] = useState(1);
  const [reviews, setReviews] = useState([]);
  const [newReview, setNewReview] = useState({ rating: 5, comment: '' });
  const { addToCart } = useCart();
  const { user } = useAuth();

  useEffect(() => {
    fetchProduct();
    fetchReviews();
  }, [id]);

  useEffect(() => {
    // Set default size based on available options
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

  const fetchReviews = async () => {
    try {
      const response = await axios.get(`${API_URL}/reviews/${id}`);
      setReviews(response.data);
    } catch (error) {
      console.error('Failed to fetch reviews:', error);
    }
  };

  const handleAddToCart = async () => {
    try {
      await addToCart(product, selectedSize, quantity);
      toast.success('Added to cart!');
    } catch (error) {
      toast.error('Failed to add to cart');
    }
  };

  const handleSubmitReview = async (e) => {
    e.preventDefault();
    if (!user) {
      toast.error('Please login to leave a review');
      navigate('/login');
      return;
    }

    try {
      await axios.post(
        `${API_URL}/reviews`,
        { product_id: id, ...newReview },
        { headers: getAuthHeaders() }
      );
      toast.success('Review submitted!');
      setNewReview({ rating: 5, comment: '' });
      fetchReviews();
      fetchProduct();
    } catch (error) {
      toast.error('Failed to submit review');
    }
  };

  if (!product) {
    return <div className="min-h-screen flex items-center justify-center">Loading...</div>;
  }

  const currentPrice = selectedSize === '125ml' ? product.price_125ml : product.price_250ml;

  return (
    <div className="min-h-screen py-12 px-6 lg:px-12 bg-purple-25" data-testid="product-detail-page">
      <div className="max-w-7xl mx-auto">
        {/* Back button */}
        <Button
          variant="ghost"
          onClick={() => navigate('/shop')}
          className="mb-8"
          data-testid="back-button"
        >
          ← Back to Shop
        </Button>

        <div className="grid lg:grid-cols-2 gap-16">
          {/* Product Image */}
          <div className="sticky top-24 h-fit">
            <div className="aspect-square rounded-2xl overflow-hidden bg-white flex items-center justify-center p-8">
              <img
                src={product.image_url}
                alt={product.name}
                className="w-full h-full object-contain"
                data-testid="product-image"
              />
            </div>
          </div>

          {/* Product Info */}
          <div>
            <h1 className="text-4xl md:text-5xl font-heading font-light mb-4" data-testid="product-name">
              {product.name}
            </h1>

            {product.rating > 0 && (
              <div className="flex items-center gap-2 mb-6" data-testid="product-rating">
                <div className="flex">
                  {[...Array(5)].map((_, i) => (
                    <Star
                      key={i}
                      className={`h-5 w-5 ${i < Math.round(product.rating) ? 'fill-yellow-500 text-yellow-500' : 'text-stone-300'}`}
                    />
                  ))}
                </div>
                <span className="text-sm text-stone-600">
                  {product.rating} ({product.reviews_count} reviews)
                </span>
              </div>
            )}

            <p className="text-xl leading-relaxed text-stone-600 mb-8" data-testid="product-description">
              {product.description}
            </p>

            {/* Size Selection */}
            <div className="mb-6">
              <p className="text-sm font-mono uppercase tracking-widest mb-3">Select Size</p>
              <div className="flex gap-3">
                {product.price_125ml && (
                  <Button
                    variant={selectedSize === '125ml' ? 'default' : 'outline'}
                    className="rounded-full flex-1"
                    onClick={() => setSelectedSize('125ml')}
                    data-testid="size-125ml"
                  >
                    125ml - ${product.price_125ml}
                  </Button>
                )}
                {product.price_250ml && (
                  <Button
                    variant={selectedSize === '250ml' ? 'default' : 'outline'}
                    className="rounded-full flex-1"
                    onClick={() => setSelectedSize('250ml')}
                    data-testid="size-250ml"
                  >
                    250ml - ${product.price_250ml?.toLocaleString()}
                  </Button>
                )}
              </div>
            </div>

            {/* Quantity */}
            <div className="mb-8">
              <p className="text-sm font-mono uppercase tracking-widest mb-3">Quantity</p>
              <div className="flex items-center gap-4">
                <Button
                  variant="outline"
                  size="icon"
                  onClick={() => setQuantity(Math.max(1, quantity - 1))}
                  data-testid="quantity-decrease"
                >
                  -
                </Button>
                <span className="text-xl font-heading w-12 text-center" data-testid="quantity-value">
                  {quantity}
                </span>
                <Button
                  variant="outline"
                  size="icon"
                  onClick={() => setQuantity(quantity + 1)}
                  data-testid="quantity-increase"
                >
                  +
                </Button>
              </div>
            </div>

            {/* Price and Actions */}
            <div className="border-t border-stone-200 pt-8 mb-8">
              <p className="text-3xl font-heading mb-6" data-testid="total-price">
                ${(currentPrice * quantity).toFixed(2)}
              </p>
              <div className="flex gap-3">
                <Button
                  size="lg"
                  className="flex-1 rounded-full"
                  onClick={handleAddToCart}
                  data-testid="add-to-cart-button"
                >
                  <ShoppingCart className="mr-2 h-5 w-5" />
                  Add to Cart
                </Button>
                <Button
                  size="lg"
                  variant="outline"
                  className="rounded-full"
                  data-testid="wishlist-button"
                >
                  <Heart className="h-5 w-5" />
                </Button>
              </div>
            </div>

            {/* Tabs */}
            <Tabs defaultValue="benefits" className="w-full" data-testid="product-tabs">
              <TabsList className="w-full">
                <TabsTrigger value="benefits" className="flex-1">Benefits</TabsTrigger>
                <TabsTrigger value="full-info" className="flex-1">Full Information</TabsTrigger>
                <TabsTrigger value="reviews" className="flex-1">Reviews</TabsTrigger>
              </TabsList>
              
              <TabsContent value="benefits" className="mt-6">
                <ul className="space-y-3">
                  {product.benefits && product.benefits.map((benefit, index) => (
                    <li key={index} className="flex items-start" data-testid={`benefit-${index}`}>
                      <span className="text-purple-600 mr-3 font-bold">✓</span>
                      <span>{benefit}</span>
                    </li>
                  ))}
                </ul>
              </TabsContent>
              
              <TabsContent value="full-info" className="mt-6">
                <div className="prose prose-stone max-w-none">
                  {product.full_content && product.full_content.map((paragraph, index) => (
                    <p key={index} className="mb-4 text-stone-700 leading-relaxed">
                      {paragraph}
                    </p>
                  ))}
                </div>
              </TabsContent>
              
              <TabsContent value="reviews" className="mt-6">
                <div className="space-y-6">
                  {/* Submit Review */}
                  {user && (
                    <Card className="p-6" data-testid="review-form">
                      <h3 className="font-heading text-xl mb-4">Write a Review</h3>
                      <form onSubmit={handleSubmitReview} className="space-y-4">
                        <div>
                          <label className="text-sm mb-2 block">Rating</label>
                          <div className="flex gap-2">
                            {[1, 2, 3, 4, 5].map((star) => (
                              <Button
                                key={star}
                                type="button"
                                variant="ghost"
                                size="sm"
                                onClick={() => setNewReview({ ...newReview, rating: star })}
                                data-testid={`rating-${star}`}
                              >
                                <Star
                                  className={`h-6 w-6 ${star <= newReview.rating ? 'fill-yellow-500 text-yellow-500' : 'text-stone-300'}`}
                                />
                              </Button>
                            ))}
                          </div>
                        </div>
                        <div>
                          <label className="text-sm mb-2 block">Comment</label>
                          <textarea
                            className="w-full border border-stone-300 rounded-lg p-3"
                            rows="4"
                            value={newReview.comment}
                            onChange={(e) => setNewReview({ ...newReview, comment: e.target.value })}
                            required
                            data-testid="review-comment"
                          />
                        </div>
                        <Button type="submit" className="rounded-full" data-testid="submit-review">
                          Submit Review
                        </Button>
                      </form>
                    </Card>
                  )}

                  {/* Reviews List */}
                  <div className="space-y-4">
                    {reviews.length > 0 ? (
                      reviews.map((review, index) => (
                        <Card key={review.id} className="p-6" data-testid={`review-${index}`}>
                          <div className="flex items-center justify-between mb-3">
                            <p className="font-medium">{review.user_name}</p>
                            <div className="flex">
                              {[...Array(5)].map((_, i) => (
                                <Star
                                  key={i}
                                  className={`h-4 w-4 ${i < review.rating ? 'fill-yellow-500 text-yellow-500' : 'text-stone-300'}`}
                                />
                              ))}
                            </div>
                          </div>
                          <p className="text-stone-600">{review.comment}</p>
                        </Card>
                      ))
                    ) : (
                      <p className="text-center text-stone-500">No reviews yet. Be the first!</p>
                    )}
                  </div>
                </div>
              </TabsContent>
            </Tabs>
          </div>
        </div>
      </div>
    </div>
  );
};