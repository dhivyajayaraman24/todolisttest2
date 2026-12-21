module.exports = {
  collectCoverageFrom: [
    'src/**/*.{js,jsx}',
    '!src/main.jsx',
    '!src/__tests__/styleMock.cjs',
  ],
  forceCoverageMatch: ['**/*.test.cjs', '**/*.test.jsx'],
  moduleNameMapper: {
    '\\.(css)$': '<rootDir>/src/__tests__/styleMock.cjs',
  },
  testEnvironment: 'jsdom',
  testMatch: ['**/*.test.cjs', '**/*.test.jsx'],
  transform: {
    '^.+\\.[jt]sx?$': 'babel-jest',
  },
};
