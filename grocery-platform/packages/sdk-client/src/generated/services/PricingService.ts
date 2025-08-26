/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { CancelablePromise } from '../core/CancelablePromise';
import { OpenAPI } from '../core/OpenAPI';
import { request as __request } from '../core/request';
export class PricingService {
    /**
     * @param variantId
     * @param qty
     * @returns any
     * @throws ApiError
     */
    public static pricingControllerGetPrice(
        variantId: string,
        qty: string,
    ): CancelablePromise<any> {
        return __request(OpenAPI, {
            method: 'GET',
            url: '/pricing/variant/{variantId}',
            path: {
                'variantId': variantId,
            },
            query: {
                'qty': qty,
            },
        });
    }
}
