def register(app):
    from routes import admin, assessment, auth, dashboard, main, settings

    for module in (main, auth, assessment, dashboard, settings, admin):
        app.register_blueprint(module.bp)
