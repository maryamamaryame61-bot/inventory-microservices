
import { apiRequest } from "./apiClient";
import { products } from "../data/products";
import { BACKEND_MODE, API_URLS } from "../config/backend";

// Ancien contrat V1 : price reste un nombre
function toV1(product) {
  return {
    ...product,
    price: product.price.amount
  };
}

// Nouveau contrat V2 : price est un objet
function toV2(product) {
  return {
    ...product,
    price: {
      amount: product.price.amount,
      currency: product.price.currency
    }
  };
}

export const catalogService = {
  // Ancienne version : compatible avec les anciens consommateurs
  async getProducts() {
    if (BACKEND_MODE.CATALOG === "mock") {
      return products.map(toV1);
    }

    const data = await apiRequest(API_URLS.CATALOG, "/v1/products");
    return data;
  },

  // Nouvelle version : contrat avec price objet
  async getProductsV2() {
    if (BACKEND_MODE.CATALOG === "mock") {
      return products.map(toV2);
    }

    return apiRequest(API_URLS.CATALOG, "/v2/products");
  },

  async getProductById(id) {
    if (BACKEND_MODE.CATALOG === "mock") {
      const product = products.find(
        (p) => String(p.id) === String(id)
      );

      return product ? toV1(product) : null;
    }

    try {
      return await apiRequest(
        API_URLS.CATALOG,
        `/v1/products/${encodeURIComponent(id)}`
      );
    } catch (error) {
      if (error.status === 404) return null;
      throw error;
    }
  },

  async getProductByIdV2(id) {
    if (BACKEND_MODE.CATALOG === "mock") {
      const product = products.find(
        (p) => String(p.id) === String(id)
      );

      return product ? toV2(product) : null;
    }

    try {
      return await apiRequest(
        API_URLS.CATALOG,
        `/v2/products/${encodeURIComponent(id)}`
      );
    } catch (error) {
      if (error.status === 404) return null;
      throw error;
    }
  }
};
