import { Module } from '@nestjs/common';
import { AppController } from './app.controller';
import { AppService } from './app.service';
import { CatalogModule } from './catalog/catalog.module';
import { PricingModule } from './pricing/pricing.module';

@Module({
  imports: [CatalogModule, PricingModule],
  controllers: [AppController],
  providers: [AppService],
})
export class AppModule {}
