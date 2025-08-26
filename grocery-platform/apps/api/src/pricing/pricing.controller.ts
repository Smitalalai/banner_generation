import { Controller, Get, Param, Query } from '@nestjs/common';

@Controller('pricing')
export class PricingController {
  @Get('variant/:variantId')
  getPrice(
    @Param('variantId') variantId: string,
    @Query('qty') qtyParam?: string,
  ) {
    const qty = Math.max(1, parseInt(qtyParam ?? '1', 10) || 1);
    const mrpByVariant: Record<string, number> = {
      v1: 285,
      v2: 70,
    };
    const tiers = [
      { min: 1, max: 5, price: 285 },
      { min: 6, max: 19, price: 270 },
      { min: 20, max: Infinity, price: 255 },
    ];
    const base = mrpByVariant[variantId] ?? 100;
    const tier = tiers.find((t) => qty >= t.min && qty <= t.max);
    const price = tier?.price ?? base;
    return { variantId, qty, price, tier: tier ? { min: tier.min, max: isFinite(tier.max) ? tier.max : null } : null };
  }
}