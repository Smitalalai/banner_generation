import { Controller, Get, Query } from '@nestjs/common';

@Controller('catalog')
export class CatalogController {
  @Get('categories')
  getCategories() {
    return [
      { id: 'fv', name: 'Fruits & Vegetables' },
      { id: 'staples', name: 'Staples' },
      { id: 'dairy', name: 'Dairy' },
      { id: 'beverages', name: 'Beverages' },
    ];
  }

  @Get('products')
  getProducts(@Query('search') search?: string) {
    const items = [
      { id: 'p1', title: 'Fortune Chakki Atta', brand: 'Fortune', variants: [{ id: 'v1', sku: 'FRT-ATTA-5KG', mrp: 285 }] },
      { id: 'p2', title: 'Amul Taaza Milk', brand: 'Amul', variants: [{ id: 'v2', sku: 'AMUL-MILK-1L', mrp: 70 }] },
    ];
    if (!search) return items;
    const s = search.toLowerCase();
    return items.filter((i) => i.title.toLowerCase().includes(s) || i.brand.toLowerCase().includes(s));
  }
}