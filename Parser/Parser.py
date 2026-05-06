# 2021115744 권구태
from Scanner.SourcePos import *
from Scanner.Token import *
from Scanner.Scanner import *
from Parser.SyntaxError import *
from ErrorReporter import *

class Parser:
    def __init__(self, lexer, reporter):
        self.scanner = lexer
        self.errorReporter = reporter
        self.currentToken = 0

    def accept(self, tokenExpected):
        if self.currentToken.kind == tokenExpected:
            self.currentToken = self.scanner.scan()
        else:
            self.syntaxError('% expected here', Token.spell(tokenExpected))
    
    def acceptIt(self):
        self.currentToken = self.scanner.scan()
    
    def syntaxError(self, messageTemplate, tokenQuoted):
        pos = self.currentToken.GetSourcePos()
        self.errorReporter.reportError(messageTemplate, tokenQuoted, pos)
        raise SyntaxError()

    @staticmethod
    def isTypeSpecifier(token):
        if token in (Token.VOID, Token.INT, Token.BOOL, Token.FLOAT):
            return True
        else:
            return False
    
    def isExprFirst(self, kind):
        return kind in (Token.ID, Token.INTLITERAL, Token.FLOATLITERAL, 
                        Token.BOOLLITERAL, Token.STRINGLITERAL, 
                        Token.LEFTPAREN, Token.PLUS, Token.MINUS, Token.NOT)

    def isStmtFirst(self, kind):
        return kind in (Token.LEFTBRACE, Token.IF, Token.WHILE, 
                        Token.FOR, Token.RETURN, Token.ID, Token.SEMICOLON)

    # ----------------------------------------------------
    # Top Level / Declarations
    # ----------------------------------------------------
    def parse(self):
        self.currentToken = self.scanner.scan()

        try:
            self.parseProgram()
            if self.currentToken.kind != Token.EOF:
                self.syntaxError('% not expected after end of program', self.currentToken.GetLexeme())
        except SyntaxError as s:
            return
        return
    
    def parseProgram(self):
        while Parser.isTypeSpecifier(self.currentToken.kind):
            self.acceptIt()
            self.accept(Token.ID)
            if self.currentToken.kind == Token.LEFTPAREN:
                self.parseFunPart()
            else:
                self.parseVarPart()
    
    def parseFunPart(self):
        self.acceptIt() # "("
        if Parser.isTypeSpecifier(self.currentToken.kind):
            self.parseParamsList()
        self.accept(Token.RIGHTPAREN)
        self.parseCompoundStmt()
    
    def parseParamsList(self):
        self.parseParamsDecl()
        while self.currentToken.kind == Token.COMMA:
            self.acceptIt()
            self.parseParamsDecl()

    def parseParamsDecl(self):
        self.parseTypeSpecifier()
        self.accept(Token.ID)
        if self.currentToken.kind == Token.LEFTBRACKET:
            self.acceptIt()
            # 배열 파라미터 내부에 리터럴 숫자가 있을 수 있음 (예: bool b[10])
            if self.currentToken.kind == Token.INTLITERAL:
                self.acceptIt()
            self.accept(Token.RIGHTBRACKET)

    def parseTypeSpecifier(self):
        if Parser.isTypeSpecifier(self.currentToken.kind):
            self.acceptIt()
        else:
            self.syntaxError('Type specifier expected', self.currentToken.GetLexeme())
    
    def parseCompoundStmt(self):
        self.accept(Token.LEFTBRACE)
        while Parser.isTypeSpecifier(self.currentToken.kind):
            self.parseVariableDefinition()
        while self.isStmtFirst(self.currentToken.kind):
            self.parseStmt()
        self.accept(Token.RIGHTBRACE)

    def parseVariableDefinition(self):
        self.parseTypeSpecifier()
        self.parseInitDecl()
        while self.currentToken.kind == Token.COMMA:
            self.acceptIt()
            self.parseInitDecl()
        self.accept(Token.SEMICOLON)

    def parseInitDecl(self):
        self.accept(Token.ID)
        if self.currentToken.kind == Token.LEFTBRACKET:
            self.acceptIt()
            if self.currentToken.kind == Token.INTLITERAL:
                self.acceptIt()
            self.accept(Token.RIGHTBRACKET)
        if self.currentToken.kind == Token.ASSIGN:
            self.acceptIt()
            self.parseInitializer()

    def parseVarPart(self):
        if self.currentToken.kind == Token.LEFTBRACKET:
            self.acceptIt()
            if self.currentToken.kind == Token.INTLITERAL:
                self.acceptIt()
            self.accept(Token.RIGHTBRACKET)
        if self.currentToken.kind == Token.ASSIGN:
            self.acceptIt()
            self.parseInitializer()
        while self.currentToken.kind == Token.COMMA:
            self.acceptIt()
            self.parseInitDecl()
        self.accept(Token.SEMICOLON)

    def parseInitializer(self):
        if self.currentToken.kind == Token.LEFTBRACE:
            self.acceptIt()
            self.parseExpr()
            while self.currentToken.kind == Token.COMMA:
                self.acceptIt()
                self.parseExpr()
            self.accept(Token.RIGHTBRACE)
        else:
            self.parseExpr()

    # ----------------------------------------------------
    # Statements
    # ----------------------------------------------------
    def parseStmt(self):
        kind = self.currentToken.kind
        if kind == Token.LEFTBRACE:
            self.parseCompoundStmt()
        elif kind == Token.IF:
            self.parseIfStmt()
        elif kind == Token.WHILE:
            self.parseWhileStmt()
        elif kind == Token.FOR:
            self.parseForStmt()
        elif kind == Token.RETURN:
            self.parseReturnStmt()
        elif kind == Token.ID:
            self.parseAssignOrCall()
            self.accept(Token.SEMICOLON)
        elif kind == Token.SEMICOLON:
            self.acceptIt()
        else:
            self.syntaxError('% not a statement', self.currentToken.GetLexeme())

    def parseIfStmt(self):
        self.accept(Token.IF)
        self.accept(Token.LEFTPAREN)
        self.parseExpr()
        self.accept(Token.RIGHTPAREN)
        self.parseStmt()
        if self.currentToken.kind == Token.ELSE:
            self.acceptIt()
            self.parseStmt()

    def parseWhileStmt(self):
        self.accept(Token.WHILE)
        self.accept(Token.LEFTPAREN)
        self.parseExpr()
        self.accept(Token.RIGHTPAREN)
        self.parseStmt()

    def parseForStmt(self):
        self.accept(Token.FOR)
        self.accept(Token.LEFTPAREN)
        
        # 첫 번째 파트: 초기화 (Assign/Call 또는 생략)
        if self.currentToken.kind == Token.ID:
            self.parseAssignOrCall()
        self.accept(Token.SEMICOLON)
        
        # 두 번째 파트: 조건식 (Expr 또는 생략)
        if self.isExprFirst(self.currentToken.kind):
            self.parseExpr()
        self.accept(Token.SEMICOLON)
        
        # 세 번째 파트: 증감식 (Assign/Call 또는 생략)
        if self.currentToken.kind == Token.ID:
            self.parseAssignOrCall()
        self.accept(Token.RIGHTPAREN)
        
        self.parseStmt()

    def parseReturnStmt(self):
        self.accept(Token.RETURN)
        if self.isExprFirst(self.currentToken.kind):
            self.parseExpr()
        self.accept(Token.SEMICOLON)

    def parseAssignOrCall(self):
        # 식별자(ID)로 시작하는 할당문(Assignment) 또는 함수호출(Call) 전담 처리
        self.accept(Token.ID)
        if self.currentToken.kind == Token.LEFTBRACKET:
            self.acceptIt()
            self.parseExpr()
            self.accept(Token.RIGHTBRACKET)
            self.accept(Token.ASSIGN)
            self.parseExpr()
        elif self.currentToken.kind == Token.ASSIGN:
            self.acceptIt()
            self.parseExpr()
        elif self.currentToken.kind == Token.LEFTPAREN:
            self.acceptIt()
            if self.isExprFirst(self.currentToken.kind):
                self.parseArgList()
            self.accept(Token.RIGHTPAREN)
        else:
            self.syntaxError('Expected =, [, or (', self.currentToken.GetLexeme())

    # ----------------------------------------------------
    # Expression Parsing (우선순위 기반)
    # ----------------------------------------------------
    def parseExpr(self):
        # 할당은 Expr이 아닌 Stmt에서 처리되므로 OR부터 시작
        self.parseOrExpr()

    def parseOrExpr(self):
        self.parseAndExpr()
        while self.currentToken.kind == Token.OR:
            self.acceptIt()
            self.parseAndExpr()

    def parseAndExpr(self):
        self.parseEqExpr()
        while self.currentToken.kind == Token.AND:
            self.acceptIt()
            self.parseEqExpr()

    def parseEqExpr(self):
        self.parseRelExpr()
        while self.currentToken.kind in (Token.EQ, Token.NOTEQ):
            self.acceptIt()
            self.parseRelExpr()

    def parseRelExpr(self):
        self.parseAddExpr()
        while self.currentToken.kind in (Token.LESS, Token.LESSEQ, Token.GREATER, Token.GREATEREQ):
            self.acceptIt()
            self.parseAddExpr()

    def parseAddExpr(self):
        self.parseMultExpr()
        while self.currentToken.kind in (Token.PLUS, Token.MINUS):
            self.acceptIt()
            self.parseMultExpr()

    def parseMultExpr(self):
        self.parseUnaryExpr()
        while self.currentToken.kind in (Token.TIMES, Token.DIV):
            self.acceptIt()
            self.parseUnaryExpr()

    def parseUnaryExpr(self):
        if self.currentToken.kind in (Token.PLUS, Token.MINUS, Token.NOT):
            self.acceptIt()
            self.parseUnaryExpr()
        else:
            self.parsePostfixExpr()

    def parsePostfixExpr(self):
        self.parsePrimaryExpr()
        while self.currentToken.kind in (Token.LEFTBRACKET, Token.LEFTPAREN):
            if self.currentToken.kind == Token.LEFTBRACKET:
                self.acceptIt()
                self.parseExpr()
                self.accept(Token.RIGHTBRACKET)
            elif self.currentToken.kind == Token.LEFTPAREN:
                self.acceptIt()
                if self.isExprFirst(self.currentToken.kind):
                    self.parseArgList()
                self.accept(Token.RIGHTPAREN)

    def parsePrimaryExpr(self):
        kind = self.currentToken.kind
        if kind in (Token.ID, Token.INTLITERAL, Token.FLOATLITERAL, Token.BOOLLITERAL, Token.STRINGLITERAL):
            self.acceptIt()
        elif kind == Token.LEFTPAREN:
            self.acceptIt()
            self.parseExpr()
            self.accept(Token.RIGHTPAREN)
        else:
            self.syntaxError('% not a primary expression', self.currentToken.GetLexeme())
    def parseArgList(self):
        self.parseExpr()
        while self.currentToken.kind == Token.COMMA:
            self.acceptIt()
            self.parseExpr()