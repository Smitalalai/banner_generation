/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { CancelablePromise } from '../core/CancelablePromise';
import { OpenAPI } from '../core/OpenAPI';
import { request as __request } from '../core/request';
export class CatalogService {
    /**
     * @returns any
     * @throws ApiError
     */
    public static catalogControllerGetCategories(): CancelablePromise<any> {
        return __request(OpenAPI, {
            method: 'GET',
            url: '/catalog/categories',
        });
    }
    /**
     * @param search
     * @returns any
     * @throws ApiError
     */
    public static catalogControllerGetProducts(
        search: string,
    ): CancelablePromise<any> {
        return __request(OpenAPI, {
            method: 'GET',
            url: '/catalog/products',
            query: {
                'search': search,
            },
        });
    }
}
