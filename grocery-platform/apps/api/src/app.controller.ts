import { Controller, Get } from '@nestjs/common';
import { AppService } from './app.service';

@Controller()
export class AppController {
  constructor(private readonly appService: AppService) {}

  @Get()
  getHello(): string {
    return this.appService.getHello();
  }

  @Get('healthz')
  getHealth() {
    return { status: 'ok', service: 'api', time: new Date().toISOString() };
  }

  @Get('version')
  getVersion() {
    return { version: process.env.npm_package_version ?? '0.0.1' };
  }
}
