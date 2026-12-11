const babel = require('next/dist/compiled/babel/core');
module.exports = function (source) {
    return babel.transformSync(source, { filename: this.resourcePath, babelrc: false, configFile: false,
        presets: [[require.resolve('next/dist/compiled/babel/preset-react'), { runtime: 'automatic' }]] }).code;
};
